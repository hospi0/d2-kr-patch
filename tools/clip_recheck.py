r"""줄마다 v3 시각(±0.3초)으로 목소리를 잘라 kotoba 로 다시 받아쓰기 → v3 글과 맞춰 봄
결과 work/clip_recheck.tsv (id·덮임·v3·kotoba(잘라서))"""
import csv,os,re,difflib,collections,numpy as np
from faster_whisper import WhisperModel
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
rows=list(csv.DictReader(open(os.path.join(ROOT,'data','voice_src.tsv'),encoding='utf-8'),delimiter='\t'))
m=WhisperModel('kotoba-tech/kotoba-whisper-v2.0-faster',device='cuda',compute_type='float16')
norm=lambda s: re.sub(r'[\s、。!！?？…・「」『』,.〜~ー-]','',s)
V={};st=collections.Counter();out=[]
for r in rows:
    key=r['id'].rsplit('_',1)[0]
    if key not in V: V={key:np.load(os.path.join(ROOT,'work','vocals',key+'.npy'))}
    a=V[key]; s=max(0,int((float(r['시작'])-0.3)*16000)); e=int((float(r['끝'])+0.3)*16000); c=a[s:e]
    if len(c)<1600: continue
    c=c/max(1e-4,np.abs(c).max())*0.9
    segs,_=m.transcribe(c,language='ja',beam_size=5,condition_on_previous_text=False,vad_filter=False,no_speech_threshold=0.9)
    kt=''.join(x.text for x in segs).strip()
    x,y=norm(r['일본어']),norm(kt)
    if not x: continue
    sm=difflib.SequenceMatcher(None,x,y); cov=sum(b.size for b in sm.get_matching_blocks())/max(len(x),len(y),1)
    g='같음' if cov>=0.8 else '조금 다름' if cov>=0.5 else '많이 다름'; st[(r['표시'][:2] or '-',g)]+=1
    out.append((r['id'],f'{cov:.2f}',r['일본어'],kt,r['표시']))
for k in sorted(st): print(k,st[k])
with open(os.path.join(ROOT,'work','clip_recheck.tsv'),'w',encoding='utf-8',newline='\n') as f:
    f.write('id\t일치\t초안\tkotoba(잘라서)\t표시\n'); [f.write('\t'.join(o)+'\n') for o in out]
