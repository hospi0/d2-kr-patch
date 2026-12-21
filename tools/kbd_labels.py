r"""사진 코멘트 키보드 판 바꾸기 단추(英大·英小·かな·カナ) 한글화 — P_SUBST02/002·003 위·아래 판 모두
칸: x = 0·34·68·102 (폭 34), 판 맨 윗줄 y = 0 / 238 (높이 34, 원본 잉크 y+8~y+26)
흰 글자·ARGB4444(알파 16단계) · 4배 초과 표본 AA · 결과 work/kbd/new/00N.png + 미리보기 work/kbd/미리보기_단추.png"""
import os,sys
from PIL import Image,ImageDraw,ImageFont
import numpy as np
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC=os.path.join(ROOT,'work','gfx','png','P_SUBST02.PVM_EXT')
OUT=os.path.join(ROOT,'work','kbd','new'); os.makedirs(OUT,exist_ok=True)
LABELS=['영대','영소','히라','카타']
FONT=r'C:\Windows\Fonts\malgunbd.ttf'
S=4
def render(t,w=28,h=19):
    # 원본 높이(19px)에 맞춰 그리고, 폭이 넘치면 가로만 좁힘 · 획 굵게(stroke)
    f=ImageFont.truetype(FONT,64*S)
    im=Image.new('L',(400*S,120*S),0); d=ImageDraw.Draw(im); d.text((8*S,8*S),t,font=f,fill=255,stroke_width=2*S,stroke_fill=255)
    g=im.crop(im.getbbox())
    gw=round(g.width*h/g.height); gw=min(gw,w)
    g=g.resize((gw*S,h*S),Image.LANCZOS).resize((gw,h),Image.BOX)
    return np.array(g)
res={}
for n in ('002','003'):
    im=np.array(Image.open(os.path.join(SRC,n+'.png')).convert('RGBA'))
    for y0 in (0,238):
        for i,t in enumerate(LABELS):
            x0=i*34
            im[y0+1:y0+33,x0:x0+34]=0                  # 칸 비우기(배경 투명)
            g=render(t)
            gh,gw=g.shape; gx=x0+(34-gw)//2; gy=y0+8+(19-gh)//2
            a=(np.round(g/17)*17).astype(np.uint8)       # 알파 16단계
            reg=im[gy:gy+gh,gx:gx+gw]; reg[...,0:3]=255; reg[...,3]=np.maximum(reg[...,3],a)
    Image.fromarray(im).save(os.path.join(OUT,n+'.png')); res[n]=im
# 미리보기: 원본/새것 윗줄을 어두운 바탕에 4배
rows=[]
for n in ('002','003'):
    for tag,src in (('원본',np.array(Image.open(os.path.join(SRC,n+'.png')).convert('RGBA'))),('한글',res[n])):
        c=Image.fromarray(src[0:34,0:272]); bg=Image.new('RGBA',c.size,(40,40,80,255)); bg.alpha_composite(c)
        rows.append(bg.resize((272*4,34*4),Image.NEAREST))
W=272*4; pv=Image.new('RGB',(W,len(rows)*34*4+len(rows)*8),(0,0,0))
for i,r in enumerate(rows): pv.paste(r,(0,i*(34*4+8)))
pv.save(os.path.join(ROOT,'work','kbd','미리보기_단추.png')); print('ok')
