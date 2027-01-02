"""Same-case blind classification of intervention targets. No similarity matching, model calls or downloads."""
from pathlib import Path
import csv,sys,openpyxl,hashlib,json,collections,statistics as st,random
d=Path(__file__).resolve().parent
def load(name):
    with (d/name).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def save(name,t):
    if 'export' in sys.argv:
        with (d/name).open('w',encoding='utf-8-sig',newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(t[0]),lineterminator='\n');w.writeheader();w.writerows(t)
    else:assert load(name)==[{k:str(v) for k,v in x.items()}for x in t]
def digest(*args):
    return hashlib.sha256(json.dumps(['JA03-r07',*args],ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
def clean(v):return ' '.join(str(v or '').split())
lookup={(r['q'],r['child_id']):r for r in load('profile_rows.csv') if r['child_id']}
qset=sorted(set(r[0] for r in lookup))
universe=[]; census=[]
for q in qset:
    w=openpyxl.load_workbook(d.parents[1]/q/(q+'_ideas_evaluation.xlsx'),read_only=True,data_only=True)
    H=[];A=[]
    for r in w['아이디어 원안 리스트'].iter_rows(min_row=2,values_only=True):
        if r[1] is not None:H.append(('H',str(r[1]),str(r[2]),list(map(clean,r[6:9]))))
    for r in w['실제 도구안 리스트'].iter_rows(min_row=2,values_only=True):
        if r[1]:
            rec=lookup[q,r[1]]
            A.append(('A',rec['unique_id'],'S' if rec['strict']=='1' else 'M' if rec['matched']=='1' else 'other',list(map(clean,r[7:10]))))
    w.close()
    census.extend((q,*r) for r in H+A)
    assert len(A) and len(H)
    for g,uid,status,card in H+sorted(A,key=lambda t:digest('pick',q,t[1]))[:len(H)]:
        assert len(card)==3 and all(card)
        universe.append((digest('shuffle',q,g,uid),dict(q=q,source=g,uid=uid,status=status),card))
assert len(universe)==418
cards=[]
for i,(_,m,c) in enumerate(sorted(universe),1):
    b='%03d'%i
    cards.append(dict(blind=b,sha256=digest(b,*c),**m,means=c[0],target=c[1],change=c[2]))
    if 'cards' in sys.argv:print(b,'|'.join(c))
if 'cards' in sys.argv:sys.exit()
# SCORE
votes=load('tendency_votes.csv')
assert len(votes)==len(cards)
seen={}
for v,r in zip(votes,cards):
    assert r['blind']==v['blind'] and r['sha256']==v['sha256'] and v['kind'] in ('P','O','I','B')
    assert v['adjust']in ('0','1') and (v['kind']=='I'or v['adjust']=='0')
    r.update(kind=v['kind'],adjust=v['adjust'])
    s=tuple(r[k]for k in ['means','target','change'])
    assert seen.setdefault(s,(v['kind'],v['adjust']))==(v['kind'],v['adjust'])
save('tendency_rows.csv',cards)
def counts(rr,g,q):
    return dict(group=g,q=q,n=len(rr),**{k:sum(r['kind']==k for r in rr)for k in 'POIB'},adjust=sum(int(r['adjust']) for r in rr),length=st.median(sum(len(r[k])for k in ['means','target','change'])for r in rr))
subs=['H','A','채택','제안','기각','M','S','other']
totals=[]
for q in ['all']+qset:
 for g in subs:
    rr=[r for r in cards if q in (r['q'],'all') and g in (r['source'],r['status'])]
    if rr:totals.append(counts(rr,g,q))
save('tendency_counts.csv',totals)
for r in totals[:8]:print(*r.values())
def ci(ds):
 rng=random.Random(107)
 boot=sorted(sum(rng.choices(ds,k=len(ds)))/len(ds) for i in range(20000))
 return round(boot[499],3), round(boot[19499],3)
tab={(x['q'],x['group']):x for x in totals}
out=[]
for h,a in [('H','A'),('채택','A'),('H','M'),('H','S'),('M','S')]:
 for k in ['P','O','I','B','adjust']:
    qs=[q for q in qset if (q,h) in tab and (q,a) in tab]
    rate=lambda q,g:100*tab[q,g][k]/tab[q,g]['n']
    ds=[rate(q,a)-rate(q,h) for q in qs]
    lo,hi=ci(ds);leave=[(sum(ds)-x)/(len(ds)-1)for x in ds]
    r=dict(reference=h,comparison=a,kind=k,questions=len(qs),base=round(st.mean(rate(q,h)for q in qs),3),compare=round(st.mean(rate(q,a)for q in qs),3),diff_pp=round(st.mean(ds),3),higher=sum(x>0 for x in ds),tied=ds.count(0),lower=sum(x<0 for x in ds),lo=lo,hi=hi,leave_low=round(min(leave),3),leave_high=round(max(leave),3))
    if h=='H'and a=='A' or k=='I':print(*r.values())
    out.append(r)
save('tendency_diffs.csv',out)
print('unique texts',len(seen))
# Literal corroboration, not a source classifier. No weights or semantic scoring.
words=['센서','감지','검출','감시','측정','신호','피드백','제어']
terms=[]
assert len(census)==1775
for q in ['all']+qset:
 for g in ['H','A','M','S','other','recommended','not_recommended','sampled']:
    ids={(x['q'],x['uid']) for x in cards if x['source']=='A'}
    recs={(r['q'],r['unique_id'])for r in lookup.values()if r['recommended']=='1'}
    z=[' '.join(c) for j,k,u,v,c in census if q in ('all',j)and(g in (k,v)or k=='A' and ((g=='sampled'and (j,u) in ids)or(g=='recommended'and (j,u)in recs)or(g=='not_recommended'and(j,u)not in recs)))]
    if not z:continue
    terms.append(dict(q=q,group=g,n=len(z),any_word=sum(any(s in c for s in words) for c in z),**{s:sum(s in c for c in z)for s in words}))
save('terms.csv',terms)
for g in ['A','S','M','sampled','recommended','not_recommended']:
    t={(r['q'],r['group']):r['any_word']/r['n']for r in terms}
    ds=[100*(t[q,g]-t[q,'H']) for q in qset if (q,g) in t]
    print('words vs H',g,len(ds),round(st.mean(ds),3),sum(x>0 for x in ds))
for h in ['H','채택']:
 for k in ['P','I']:
    ds=[]
    for q in qset:
        get=lambda g:tab[q,g][k]/tab[q,g]['n']
        ds.append((100*(get('A')-get(h)),q))
    print(h,k,'remove three largest abs',round(st.mean(v for v,q in sorted(ds,key=lambda a:abs(a[0]))[:-3]),3),'remove Q030',round(st.mean(v for v,q in ds if q!='Q-030'),3))
# Repeated same-row checks across datasets, interpreted as sensitivity to the information shown.
keys={(x['q'],x['source'],x['uid']):x['kind']for x in cards}
a=[(keys[k],r['type'])for r in load('paired_rows.csv')if(k:=(r['q'],'H' if r['group']=='human' else 'A',r['key']))in keys]
b=[(keys[k],r['ja_type'])for r in load('profile_rows.csv')if r['ja_type'] and(k:=(r['q'],'A',r['unique_id']))in keys]
for k in [a,b]:print('same id',len(k),'same type',sum(i==j for i,j in k))
