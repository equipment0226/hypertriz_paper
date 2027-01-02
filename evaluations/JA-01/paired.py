"""JA-02. Same-format comparison on 18 shared cases. Local data only, no generation.
python -B evaluations/JA-01/paired.py cards|verify
"""
from pathlib import Path
import csv,sys,hashlib,json,openpyxl,collections,statistics
out=Path(__file__).resolve().parent
root=out.parents[1]
def read(p):
    with open(out/p,encoding='utf-8-sig')as f:return list(csv.DictReader(f))
def save(name,rows):
    if 'export' in sys.argv:
        with open(out/name,'w',encoding='utf-8-sig',newline='')as f:
            w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
            w.writeheader();w.writerows(rows)
    else: assert read(name)==[{k:str(v)for k,v in row.items()}for row in rows]
def clean(x):return ' '.join(str(x or '').split())
def h(*x):return hashlib.sha256('|'.join(['HTR-JA02-07',*x]).encode()).hexdigest()
def load():
    r=read('profile_rows.csv')
    wb=openpyxl.load_workbook(root/'total evalset.xlsx',read_only=True,data_only=True)
    questions={str(x[0])[-3:]:list(map(clean,x[3:6]))for x in wb.worksheets[0].values if str(x[0]).startswith('Q')}
    wb.close()
    ans=[]
    for q in sorted({x['q']for x in r if x['strict']=='1'},key=lambda z:h(z)):
        query=questions[q[-3:]]
        assert query[0]
        w=openpyxl.load_workbook(root/q/(q+'_ideas_evaluation.xlsx'),read_only=True,data_only=True)
        source={x['child_id']:x for x in r if x['q']==q and x['child_id']}
        pools=collections.defaultdict(list)
        for row in w['아이디어 원안 리스트'].iter_rows(min_row=2,values_only=True):
            if row[2]=='채택':pools['human'].append((str(row[1]),list(map(clean,row[6:9]))))
        for row in w['실제 도구안 리스트'].iter_rows(min_row=2,values_only=True):
            if not row[1]:continue
            x=source[row[1]]
            for g in ['matched','strict']:
                if x[g]=='1':pools[g].append((x['unique_id'],list(map(clean,row[7:10]))))
        w.close()
        picked=[]
        for g in ['human','matched','strict']:
            assert len(pools[g])>=2 and len(dict(pools[g]))==len(pools[g])
            for uid,triple in sorted(pools[g],key=lambda x:h(q,g,x[0]))[:2]:
                assert len(triple)==3 and all(triple)
                picked.append((h('order',q,g,uid),g,uid,triple))
        for _,g,uid,triple in sorted(picked):
            bid='%03d'%(len(ans)+1)
            sha=hashlib.sha256(json.dumps([bid,query,triple],ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
            ans.append((dict(blind=bid,q=q,group=g,key=uid,input_sha256=sha),query,triple))
    assert len(ans)==108
    return ans
data=load()
if 'cards' in sys.argv:
    for i,(meta,query,triple)in enumerate(data):
        if i%6==0:print('Q',*query,sep=' | ')
        print(meta['blind'],' / '.join(triple))
    sys.exit()
votes=read('paired_votes.csv')
policy=read('kpis.csv')
kpi={x['q']:x for x in policy}
assert len(votes)==len(data)==108 and len(policy)==len(kpi)==18
rows=[]
same={}
for (meta,query,triple),v in zip(data,votes):
    assert meta['blind']==v['blind'] and meta['input_sha256']==v['input_sha256'] and v['reason']
    assert v['kpi_sha256']==h(*kpi[meta['q']].values())
    a,b,c=[int(v[k])for k in ['k1','k2','adaptive']]
    assert a in range(3) and b in range(3) and c in (0,1) and v['type'] in ['P','O','I','B']
    dup=(meta['q'],tuple(triple))
    rating=(a,b,c,v['type'])
    assert same.setdefault(dup,rating)==rating
    rows.append(dict(**meta,means=triple[0],target=triple[1],change=triple[2],k1=a,k2=b,adaptive=c,type=v['type'],reason=v['reason']))
save('paired_rows.csv',rows)
def summarize(z,g,q):
    a=dict(group=g,q=q,n=len(z))
    assert a['n']==(36 if q=='all' else 2)
    for k in ['k1','k2']:
        for i in range(3):a[k+'_'+str(i)]=sum(x[k]==i for x in z)
    for cutoff in (2,1):
        a['any_'+str(cutoff)]=sum(max(x['k1'],x['k2'])>=cutoff for x in z)
        a['both_'+str(cutoff)]=sum(min(x['k1'],x['k2'])>=cutoff for x in z)
    a['adaptive']=sum(x['adaptive'] for x in z)
    for u in 'POIB':a[u]=sum(x['type']==u for x in z)
    assert a['k1_2']+a['k2_2']==a['any_2']+a['both_2']
    return a
sums=[]
for q in ['all']+sorted({x['q']for x in rows}):
    for g in ['human','matched','strict']:
        z=[x for x in rows if x['group']==g and q in ('all',x['q'])]
        sums.append(summarize(z,g,q))
save('paired_summary.csv',sums)
for x in sums[:3]:print(x)
print('Distinct q+triple:',len(same))
