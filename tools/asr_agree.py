# v3 줄마다 같은 시간대(±0.8초) kotoba 글과 글자 비교 → 진짜로 다른 줄만 추림
import csv,json,re,difflib,collections,sys
rows=list(csv.DictReader(open('data/voice_src.tsv',encoding='utf-8'),delimiter='\t'))
K={}
def kseg(key):
    if key not in K:
        try: K[key]=json.load(open(f'work/asr3/{key}.kotoba.json',encoding='utf-8'))['segs']
        except Exception: K[key]=[]
    return K[key]
norm=lambda s: re.sub(r'[\s、。!！?？…・「」『』,.]','',s)
out=[];st=collections.Counter()
for r in rows:
    if r['표시']=='kotoba만': continue
    key=r['id'].rsplit('_',1)[0]; s,e=float(r['시작']),float(r['끝'])
    kt=''.join(g[2] for g in kseg(key) if g[1]>s-0.8 and g[0]<e+0.8)
    a,b=norm(r['v3']),norm(kt)
    if not a: continue
    sm=difflib.SequenceMatcher(None,a,b); cov=sum(m.size for m in sm.get_matching_blocks())/len(a)
    g='같음' if cov>=0.8 else '조금 다름' if cov>=0.5 else '많이 다름'
    st[g]+=1
    if g=='많이 다름': out.append((r['id'],f'{cov:.2f}',r['v3'],kt))
print(dict(st))
with open('work/asr_disagree.tsv','w',encoding='utf-8',newline='\n') as f:
    f.write('id\t덮임\tv3\tkotoba(같은 시간)\n'); [f.write('\t'.join(x)+'\n') for x in out]
