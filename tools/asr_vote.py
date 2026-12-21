r"""받아쓰기 세 갈래 비교 — 초안(data/voice_src.tsv) · 잘라서 v3(work/clip_recheck_v3.tsv) · 잘라서 kotoba(work/clip_recheck.tsv)
분류: 맞음(초안이 둘 중 하나와 ≥0.75) · 고침(두 재받아쓰기끼리 ≥0.7 인데 초안과 다름 → 원문 교체 후보) ·
      헛것(재받아쓰기 둘 다 초안과 <0.4, 또는 둘 다 짧은 외침) · 애매(나머지)
결과 work/asr_vote.tsv (id·분류·초안·v3잘라서·kotoba잘라서·번역)"""
import csv,re,difflib,os,collections
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
norm=lambda s: re.sub(r'[\s、。!！?？…・「」『』,.〜~ー\-]','',s)
def sim(a,b):
    a,b=norm(a),norm(b)
    if not a or not b: return 0.0
    m=sum(x.size for x in difflib.SequenceMatcher(None,a,b,autojunk=False).get_matching_blocks())
    return m/max(len(a),len(b))
def load(p):
    d={}
    for r in csv.reader(open(os.path.join(ROOT,'work',p),encoding='utf-8'),delimiter='\t'):
        if r and r[0]!='id': d[r[0]]=r[3]
    return d
A=load('clip_recheck_v3.tsv'); B=load('clip_recheck.tsv')
tr={r[0]:r[2] for r in csv.reader(open(os.path.join(ROOT,'data','tr_ko.tsv'),encoding='utf-8'),delimiter='\t')}
SHOUT=re.compile(r'^[ぁ-んァ-ヶー〜っッ!！?？…・、。\s]{0,5}$')
out=[];c=collections.Counter()
for r in csv.DictReader(open(os.path.join(ROOT,'data','voice_src.tsv'),encoding='utf-8'),delimiter='\t'):
    i=r['id']; d=r['일본어']; a=A.get(i,''); b=B.get(i,'')
    da,db,ab=sim(d,a),sim(d,b),sim(a,b)
    if max(da,db)>=0.75: g='맞음'
    elif ab>=0.7 and len(norm(a))>=3: g='고침'
    elif (da<0.4 and db<0.4) or (SHOUT.match(a) and SHOUT.match(b)): g='헛것'
    else: g='애매'
    c[g]+=1
    out.append((i,g,'%.2f/%.2f/%.2f'%(da,db,ab),d,a,b,tr.get('V_'+i,tr.get('M_'+i,''))))
with open(os.path.join(ROOT,'work','asr_vote.tsv'),'w',encoding='utf-8',newline='\n') as f:
    f.write('id\t분류\t일치(초안-v3/초안-ko/v3-ko)\t초안\tv3잘라서\tkotoba잘라서\t번역\n')
    for o in out: f.write('\t'.join(o)+'\n')
print(dict(c))
