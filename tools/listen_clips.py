# 귀 확인 줄(대조·kotoba만)을 원음에서 잘라 work/listen/<id>.wav + work/listen/목록.tsv
import csv,os,subprocess
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FF=r"C:\claude\utils\ffmpeg-9.0.1-essentials_build\bin\ffmpeg.exe"
out=os.path.join(ROOT,'work','listen'); os.makedirs(out,exist_ok=True)
rows=[r for r in csv.DictReader(open(os.path.join(ROOT,'data','voice_src.tsv'),encoding='utf-8'),delimiter='\t') if r['표시']]
with open(os.path.join(out,'목록.tsv'),'w',encoding='utf-8',newline='\n') as f:
    f.write('파일\t표시\t초안\t다른 모델\t고친 글(여기에)\n')
    for r in rows:
        key=r['id'].rsplit('_',1)[0]; s=max(0,float(r['시작'])-0.5); d=float(r['끝'])+0.5-s
        subprocess.run([FF,'-v','error','-y','-ss','%.2f'%s,'-t','%.2f'%d,'-i',os.path.join(ROOT,'work','audio',key+'.wav'),os.path.join(out,r['id']+'.wav')])
        f.write('%s.wav\t%s\t%s\t%s\t\n'%(r['id'],r['표시'],r['일본어'],r['kotoba']))
print(len(rows))
