# ADX 머리 점검: 암호화 표시·채널·표본 수 대 디코드 wav 길이
import glob,struct,collections,os,wave,sys
c=collections.Counter();bad=[]
for f in sorted(glob.glob('work/adx/*/*.adx')):
    b=open(f,'rb').read(0x40)
    off=struct.unpack('>H',b[2:4])[0]; enc=b[4]; bs=b[5]; bits=b[6]; ch=b[7]
    sr=struct.unpack('>I',b[8:12])[0]; ns=struct.unpack('>I',b[12:16])[0]; ver=b[0x12]; flg=b[0x13]
    c[(enc,bs,bits,ch,sr,ver,flg)]+=1
    sz=os.path.getsize(f); need=off+4+ (ns+31)//32*bs*ch
    d=f.split(os.sep)[-2] if os.sep in f else f.split('/')[-2]
    if sz<need: bad.append((f,sz,need))
for k,v in c.most_common(): print('enc,bs,bits,ch,sr,ver,flg',k,v)
print('파일이 머리 길이보다 짧음',len(bad)); [print(*x) for x in bad[:10]]
