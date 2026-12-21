# 표준 CRI ADX 직접 디코드 → ffmpeg 결과와 비교
import struct,math,sys,subprocess,numpy as np
def dec(path):
    b=open(path,'rb').read()
    off=struct.unpack('>H',b[2:4])[0]; bs=b[5]; ch=b[7]; sr=struct.unpack('>I',b[8:12])[0]
    ns=struct.unpack('>I',b[12:16])[0]; cut=struct.unpack('>H',b[16:18])[0]
    a=math.sqrt(2)-math.cos(2*math.pi*cut/sr); bb=math.sqrt(2)-1; c=(a-math.sqrt((a+bb)*(a-bb)))/bb
    c1=int(c*8192); c2=int(-(c*c)*4096)
    p=off+4; out=np.zeros((ns,ch),np.int32); h=[[0,0] for _ in range(ch)]; n=0
    while n<ns:
        for k in range(ch):
            blk=b[p:p+bs]; p+=bs; sc=struct.unpack('>H',blk[:2])[0]
            if sc&0x8000: return out[:n]
            for i in range(32):
                if n+i>=ns: break
                v=blk[2+i//2]; v=(v>>4) if i%2==0 else v&15
                if v>=8: v-=16
                s=v*sc + ((c1*h[k][0]+c2*h[k][1])>>12)
                s=max(-32768,min(32767,s)); h[k][1]=h[k][0]; h[k][0]=s; out[n+i,k]=s
        n+=32
    return out
f=sys.argv[1]; r=dec(f)
raw=subprocess.run([r'C:\claude\utils\ffmpeg-9.0.1-essentials_build\bin\ffmpeg.exe','-v','error','-i',f,'-f','s16le','-'],capture_output=True).stdout
ff=np.frombuffer(raw,np.int16).reshape(-1,r.shape[1]).astype(np.int32)
m=min(len(r),len(ff)); d=np.abs(r[:m]-ff[:m])
print(f, '길이',len(r),len(ff),'최대차',d.max(),'평균차',round(d.mean(),3),'rms',int(np.sqrt((r**2).mean())))
