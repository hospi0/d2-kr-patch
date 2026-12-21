# -*- coding: utf-8 -*-
r"""배포 묶음 — dist/<NAME>/ : 디스크 1~4 트랙 3 xdelta + xdelta.exe + readme.txt(CP949) + 한글패치_적용.bat(CP949)
  (스타랜서 tools/make_dist.py 를 옮김, 2026-12-21)
  12-21: 원래 조작 / 모던 컨트롤 고르기 — 기본 xdelta(원본 → 원래 조작판) + 모던 xdelta(원래 조작판 → 모던판, D2KR.BIN 만 달라 작음).
  bat 이 1·2 를 물어 2 면 두 번째 패치를 이어 적용. 빌드 = work/scripts/build_dist_both.sh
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
OUTD = lambda n: os.path.join(ROOT, 'work', 'build', 'disc_classic', 'd%d' % n)             # 원래 조작판(MODERN=0 빌드 사본)
MODD = lambda n: os.path.join(ROOT, 'work', 'build', 'disc', 'd%d' % n)                     # 모던 컨트롤판(MODERN=1, F: 설치본)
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
echo.
echo   조작 방식을 고르세요
echo     1 = 원래 조작(탱크 컨트롤)
echo     2 = 모던 컨트롤(스틱·십자키를 누른 방향으로 바로 걷기, 카메라 기준)
echo.
set "SEL="
set /p SEL=  번호(1 또는 2)를 입력하고 Enter: 
if not "%SEL%"=="2" set SEL=1
echo.
{body}
if "%OK%"=="0" echo   [오류] 원본 디스크의 트랙 3 파일을 이 폴더에 넣어 주세요 - readme 참고.
pause
"""
BAT1 = r"""if exist "%~dp0{bin}" (
  "%XD%" -d -f -s "%~dp0{bin}" "%~dp0{patch}" "%~dp0{kbin}"
  if errorlevel 1 (
    echo   [오류] {ebin} 패치 실패 - 원본이 다를 수 있습니다 - readme 의 원본md5 확인.
  ) else if "%SEL%"=="2" (
    "%XD%" -d -f -s "%~dp0{kbin}" "%~dp0{mpatch}" "%~dp0{tbin}"
    if errorlevel 1 (
      echo   [오류] {ebin} 모던 컨트롤 패치 실패.
    ) else (
      del "%~dp0{kbin}"
      ren "%~dp0{tbin}" "{kbin}"
      echo   완료^(모던 컨트롤^): "{kbin}"
      set OK=1
    )
  ) else (
    echo   완료^(원래 조작^): "{kbin}"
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
        print('디스크 %d 트랙 3 원본md5 %s → 패치md5 %s · %s %d B' % (t, o, want, patch, os.path.getsize(pp)), flush=True)
        mout = tf(MODD, t); mpatch = NAME + '_Disc%d_Modern.xdelta' % t; mp = os.path.join(d, mpatch)
        subprocess.run([XDELTA, '-e', '-9', '-B', '1073741824', '-f', '-s', out, mout, mp], check=True)
        subprocess.run([XDELTA, '-d', '-f', '-B', '1073741824', '-s', out, mp, chk], check=True)
        mwant, mgot = md5(mout), md5(chk)
        os.remove(chk)
        assert mgot == mwant and mwant != want, ('모던 패치 결과 다름', t)
        assert str(t) in os.environ.get('SKIP_F', '') or md5(tf(INSTD, t)) == mwant, ('F: 설치본(모던)과 빌드가 다름', t)   # SKIP_F=1 = 그 디스크는 F: 설치 안 함(플레이 중)
        print('   모던 컨트롤 패치md5 %s · %s %d B' % (mwant, mpatch, os.path.getsize(mp)), flush=True)
        fmt.update({'bin%d' % t: b, 'o%d' % t: o, 'd%d' % t: want, 'm%d' % t: mwant})
        kb = b[:-4] + ' [KR].bin'
        bats.append(BAT1.format(bin=b, ebin=b.replace('(', '^(').replace(')', '^)'), patch=patch, mpatch=mpatch, kbin=kb, tbin=kb[:-4] + '.tmp')); wants.append(want); pats.append(pp); wants.append(mwant); pats.append(mp)   # ebin = 블록 안 echo 괄호 막기
    shutil.copy2(XDELTA, os.path.join(d, 'xdelta.exe'))
    readme = README.format(**fmt)
    for w, pp in zip(wants, pats):
        assert ('md5 : ' + w) in readme and md5(pp) not in readme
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
