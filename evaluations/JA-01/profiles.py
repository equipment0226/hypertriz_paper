"""Rev 0.7 descriptive profiles. Run at repo root with python -B evaluations/JA-01/profiles.py.
No model calls. Prints summaries and checks published tables. Use 'export' in a working copy to rebuild.
"""
from pathlib import Path
import csv,sys,statistics as st,openpyxl
from collections import Counter, defaultdict
out=Path(__file__).resolve().parent
repo=out.parents[1]
def read(p):
    with open(p,encoding='utf-8-sig')as f:return list(csv.DictReader(f))
def save(filename,rows):
    if 'export' in sys.argv[1:]:
        with open(out/filename,'w',encoding='utf-8-sig',newline='')as f:
            w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
            w.writeheader();w.writerows(rows)
    else: assert read(out/filename)==[{k:str(v)for k,v in row.items()}for row in rows]
rows=read(out/'links.csv')
qset=sorted(set(r['q']for r in rows))
assert len(qset)==20 and 'Q-018' not in qset
orig={(v['q'],v['representative']):v for v in read(repo/'evaluations/RAILWAY-STAGES/results/matched.csv')}
par={(v['question'],v['merged_id']):v for v in read(repo/'paper/inputs/parents.csv')}
judge={v['blind']:v for v in read(out/'ratings.csv')}
classes={}
for q in qset:
    wb=openpyxl.load_workbook(repo/q/(q+'_ideas_evaluation.xlsx'),data_only=True,read_only=True)
    for r in wb['도구별 판정'].iter_rows(min_row=2,values_only=True):
        if not r[1]:continue
        assert r[0]==q and (q,r[1])not in classes
        classes[q,r[1]]=r[4]
    wb.close()
assert len(classes)==1565
for x in rows:
    key=x['q'],x['unique_id']
    v=orig[key]
    assert x['literature']==v['match']
    x['category']=classes[(x['q'],x['child_id'])] if x['child_id'] else '미수록'
    x['added']=int(x['category']in('다른 원리','새 조합'))
    x['outside']=int(x['literature']=='비대응')
    x['strict']=x['added']*x['outside']
    x['matched']=int(x['literature']in('부분 일치','핵심 일치'))
    x['domain']=par[key]['domain']
    x['tracks']=len(set(v['tracks'].split()))
    x['support']=int(v['support'])
    x['d2_only']=int(v['depth2_raw']==v['support'] and x['support']>0)
    x['ifr_only']=int(x['origins']=='extra_only')
    x['link1']=int(judge.get(x['blind'],{}).get('link')=='1')
save('profile_rows.csv',rows)
def stat(name,r):
    cnt=lambda key,val:sum(x[key]==val for x in r)
    return dict(group=name,n=len(r),qs=len(set(x['q']for x in r)),outside=cnt('outside',1),matched=cnt('matched',1),added=cnt('added',1),strict=cnt('strict',1),biz=cnt('domain','biz'),multiple=sum(x['tracks']>1 for x in r),all6=cnt('tracks',6),median_support=st.median(x['support'] for x in r),support1=cnt('support',1),d2_only=cnt('d2_only',1),ifr_only=cnt('ifr_only',1),recommended=cnt('recommended','1'),ma_n=sum(bool(x['ma_class'])for x in r),ma_gc=cnt('ma_class','goal_or_constraint'),ma_m0=cnt('ma_class','mechanism_0'),ma_m1=cnt('ma_class','mechanism_1'),ma_pass=cnt('ma_class','pass'),ja_n=sum(bool(x['blind'])for x in r),ja_review=cnt('ja_class','review'),ja_clarify=cnt('ja_class','clarify'),ja_rework=cnt('ja_class','rework'),P=cnt('ja_type','P'),O=cnt('ja_type','O'),I=cnt('ja_type','I'),B=cnt('ja_type','B'),link1=cnt('link1',1))
sums=[stat('all',rows),stat('reported',[r for r in rows if r['child_id']])]
for key in ['outside','matched','added','strict']:
    sums.append(stat(key,[r for r in rows if r[key]]))
for key in ['literature','category','domain','q']:
    for v in sorted(set(x[key]for x in rows)):
        sums.append(stat(key+'_'+v,[x for x in rows if x[key]==v]))
for q in qset:
    for key in ['outside','matched','strict','added']:
        z=[x for x in rows if x[key] and x['q']==q]
        if z:sums.append(stat(q+'_'+key,z))
assert [sums[0][x]for x in ['n','added','outside','matched','multiple','d2_only','ifr_only','ma_n','ja_n']]==[1644,827,1009,544,1233,425,309,400,120]
save('profiles.csv',sums)
for x in sums[:6]:print(*x.values())
index={row['group']:row for row in sums}
for key in ('multiple','support1','d2_only','ifr_only','recommended','all6','biz','median_support'):
    for label in ['strict','outside']:
        rate=lambda a:a[key]/(a['n']if key!='median_support' else 1)
        diff=[rate(index[q+'_'+label])-rate(index[q+'_matched'])for q in qset if q+'_'+label in index and q+'_matched' in index]
        print(label,key,len(diff),sum(v>0 for v in diff),sum(v==0 for v in diff),sum(v<0 for v in diff),round(st.mean(diff),4),round(st.median(diff),4))
