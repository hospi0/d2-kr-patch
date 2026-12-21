r"""번역 자동 검사 — data/tr_ko.tsv
숫자 불일치 · 원문 이름이 번역에 없음 · 물음표 불일치 · 길이 비율 이상 · 부호 뒤 공백 없음(빌더가 지움, 참고) → work/tr_check.tsv"""
import csv,re,os
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
rows=[r for r in csv.reader(open(os.path.join(ROOT,'data','tr_ko.tsv'),encoding='utf-8'),delimiter='\t')][1:]
NAMES={'ローラ':'로라','キンバリー':'킴벌리','パーカー':'파커','ジェニー':'제니','ルーシー':'루시','リンダ':'린다','トム':'톰','マーサ':'마사','ケニー':'케니','シャドウ':'섀도','デビッド':'데이비드','デヴィッド':'데이비드','デビット':'데이비드','デイビッド':'데이비드','パートン':'파튼'}
z2h=str.maketrans('０１２３４５６７８９','0123456789')
KN={'一':1,'二':2,'三':3,'四':4,'五':5,'六':6,'七':7,'八':8,'九':9,'十':10}
out=[]
for r in rows:
    i,ja,ko=r[0],r[1],r[2]
    j=ja.translate(z2h)
    nj=sorted(re.findall(r'\d+',j)); nk=sorted(re.findall(r'\d+',ko))
    if nj!=nk and nj: out.append((i,'숫자',ja,ko))
    for n,k in NAMES.items():
        if n in ja and k not in ko: out.append((i,'이름 '+n,ja,ko))
    if ('?' in j or '？' in j) != ('?' in ko) and not i.startswith('GFX'): out.append((i,'물음표',ja,ko))
    lj=len(re.sub(r'\s','',ja)); lk=len(re.sub(r'\s','',ko))
    if lj>=6 and (lk>lj*2.2 or lk<lj*0.35): out.append((i,'길이 %d→%d'%(lj,lk),ja,ko))
with open(os.path.join(ROOT,'work','tr_check.tsv'),'w',encoding='utf-8',newline='\n') as f:
    f.write('id\t검사\t일본어\t한국어\n'); [f.write('\t'.join(o)+'\n') for o in out]
import collections; print(collections.Counter(o[1].split()[0] for o in out))
