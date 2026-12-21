r"""글자 그림을 줄·덩어리(가로 틈 >= GAP)로 나눠 상자 번호를 매긴 확인용 그림 + 상자 목록
python tools/gfx_seg.py <png> [GAP] → work/gfx/seg/<이름>.png / .tsv (번호·x0·y0·x1·y1)"""
import os,sys
import numpy as np
from PIL import Image,ImageDraw,ImageFont
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def seg(path,gap=10,thr=40):
    a=np.array(Image.open(path).convert('RGBA')); al=a[:,:,3]
    # 불투명 바탕이면 밝기로
    if (al>200).mean()>0.9:
        lum=a[:,:,:3].mean(2); bgv=np.median(lum); ink=np.abs(lum-bgv)>60
    else: ink=al>thr
    rows=[];s=None
    for y in range(ink.shape[0]+1):
        on=y<ink.shape[0] and ink[y].any()
        if on and s is None:s=y
        if not on and s is not None: rows.append((s,y-1));s=None
    boxes=[]
    for y0,y1 in rows:
        cols=ink[y0:y1+1].any(0); xs=np.nonzero(cols)[0]
        st=xs[0];pv=xs[0]
        for x in list(xs[1:])+[10**9]:
            if x-pv>gap: boxes.append((st,y0,pv,y1)); st=x
            pv=x
    return a,boxes
if __name__=='__main__':
    p=sys.argv[1]; gap=int(sys.argv[2]) if len(sys.argv)>2 else 10
    a,boxes=seg(p,gap)
    n=os.path.basename(os.path.dirname(p)).replace('.PVM_EXT','')+'_'+os.path.basename(p)[:-4] if p.count('_EXT') else os.path.basename(p)[:-4]
    out=os.path.join(ROOT,'work','gfx','seg'); os.makedirs(out,exist_ok=True)
    k=2; im=Image.new('RGBA',(a.shape[1],a.shape[0]),(40,40,80,255)); im.alpha_composite(Image.fromarray(a)); im=im.resize((a.shape[1]*k,a.shape[0]*k),Image.NEAREST).convert('RGB')
    d=ImageDraw.Draw(im); f=ImageFont.truetype(r'C:\Windows\Fonts\malgunbd.ttf',14)
    with open(os.path.join(out,n+'.tsv'),'w',encoding='utf-8') as o:
        for i,(x0,y0,x1,y1) in enumerate(boxes):
            d.rectangle((x0*k,y0*k,x1*k+1,y1*k+1),outline=(255,0,0)); d.text((x0*k,y0*k-2),str(i),fill=(0,255,0),font=f)
            o.write('%d\t%d\t%d\t%d\t%d\n'%(i,x0,y0,x1,y1))
    im.save(os.path.join(out,n+'.png')); print(n,len(boxes))
