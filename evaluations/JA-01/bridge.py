"""Link the two source predicates to references and to KPI portfolios. No model calls."""
from pathlib import Path
import csv,sys,collections,openpyxl
out=Path(__file__).resolve().parent
def read(p):
    with open(out/p,encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def save(name,rows):
    if 'export' in sys.argv:
        with open(out/name,'w',encoding='utf-8-sig',newline='')as f:
            w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
            w.writeheader();w.writerows(rows)
    else: assert read(name)==[{k:str(v)for k,v in row.items()}for row in rows]
d=read('profile_rows.csv')
def mask(r):return r['d2_only']+r['ifr_only']
def n(z,k):return sum(x[k]=='1' for x in z)
def stats(z,q,k):
    return dict(q=q,mask=k,n=len(z),with_record=sum(bool(r['child_id'])for r in z),matched=n(z,'matched'),outside=n(z,'outside'),strict=n(z,'strict'),strict_rec=sum(r['recommended']==r['strict']=='1'for r in z),strict_multitrack=sum(r['strict']=='1'and int(r['tracks'])>1 for r in z))
qs=sorted(set(r['q'] for r in d))
a=[stats([r for r in d if q in ('all',r['q']) and mask(r) in k],q,k) for q in ['all']+qs for k in ['00','10','01','11','10 01 11']]
print(*a[:5],sep='\n')
save('bridge.csv',a)
lookup={(r['q'],r['child_id']):r for r in d if r['child_id']}
refs=collections.defaultdict(set)
grps=collections.defaultdict(list)
for q in qs:
    w=openpyxl.load_workbook(out.parents[1]/q/(q+'_ideas_evaluation.xlsx'),read_only=True,data_only=True)
    for x in w['전수 대조'].iter_rows(min_row=2,values_only=True):
        if x[5]in ('핵심 일치','부분 일치'):
            refs[q,x[1],x[2]].add(mask(lookup[q,x[3]]))
    for x in w['도구별 판정'].iter_rows(min_row=2,values_only=True):
        if x[4]in ('다른 원리','새 조합'):
            assert x[5]
            grps[q,x[5]].append(lookup[q,x[1]])
    w.close()
vals=[]
for q in ['all']+qs:
    R=[(k,v) for k,v in refs.items() if q in ('all',k[0])]
    G=[v for k,v in grps.items() if q in ('all',k[0])]
    A=[v for k,v in R if k[-1]=='채택']
    S=[v for v in G if all(r['strict']=='1' for r in v)]
    vals.append(dict(q=q,covered=len(R),adopted=len(A),covered_only=sum('00'not in v for k,v in R),adopted_only=sum('00'not in v for v in A),adopted_both=sum('00'in v and len(v)>1 for v in A),adopted_neither=sum(v=={'00'}for v in A),groups=len(G),groups_all_strict=len(S),groups_any_strict=sum(any(r['strict']=='1' for r in v)for v in G),groups_all_strict_only=sum(all(mask(r)!='00' for r in v) for v in S),strict_groups_rec=sum(any(r['recommended']=='1'for r in v)for v in S)))
print(vals[0])
save('group_check.csv',vals)
z=read('paired_rows.csv')
K=[]
for q in sorted({r['q']for r in z}):
    rr={'q':q}
    for g in ('human','matched','strict'):
        s=[r for r in z if r['group']==g and r['q']==q]
        assert len(s)==2
        rr[g]=sum(2**i * any(r[k]=='2'for r in s)for i,k in enumerate(('k1','k2')))
    K.append(rr)
for g in ('human','matched','strict'):
    print(g,collections.Counter(x[g] for x in K))
for g in ('matched','strict'):
    print('beyond human',g,[x['q']for x in K if x[g]&~x['human']])
    print('beyond AI',g,[x['q']for x in K if x['human']&~x[g]])
print('beyond H + M',[x['q']for x in K if x['strict']&~(x['human']|x['matched'])])
print('both vs either',collections.Counter(x['human']|x['strict']for x in K))
save('portfolios.csv',K)
from itertools import product
pairs=[]
for item in K:
    q=item['q']
    def vals(g):
        return [sum(2**i*(r[k]=='2')for i,k in enumerate(('k1','k2'))) for r in z if r['q']==q and r['group']==g]
    hh,mm,ss=map(vals,['human','matched','strict'])
    for name,u,v in [('HH',hh[:1],hh[1:]),('MM',mm[:1],mm[1:]),('SS',ss[:1],ss[1:]),('HS',hh,ss),('HM',hh,mm),('MS',mm,ss)]:
        vv=[i|j for i,j in product(u,v)]
        pairs.append(dict(q=q,pair=name,n=len(vv),both=vv.count(3),favorable=vv.count(3)/len(vv),any=sum(i>0 for i in vv)/len(vv)))
for g in ('HH','MM','SS','HS','HM','MS'):
    p=[r for r in pairs if r['pair']==g]
    print(g, sum(x['both']for x in p),sum(x['n']for x in p),sum(x['favorable']>0 for x in p),sum(x['any']for x in p))
save('budget2.csv',pairs)
