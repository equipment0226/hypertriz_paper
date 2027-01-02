"""python -B verification/curves_R5_1.py [output_folder]
Exact conditional expectations at fixed clusters. No generation, inference or API.
Within each question use uniform random subsets of size k, with linear interpolation
(randomized rounding at adjacent integer sizes for fractional effort).
"""
from collections import Counter,defaultdict
import csv,math,sys
from pathlib import Path
root=Path(__file__).resolve().parent
out=Path(sys.argv[1]) if len(sys.argv)>1 else root/'curves'
out.mkdir(exist_ok=True,parents=True)
def read(k,sub='funnel'):return list(csv.DictReader((root/sub/(k+'.csv')).open(encoding='utf-8-sig')))
def save(k,z):
 with (out/(k+'.csv')).open('w',encoding='utf-8-sig',newline='')as f:
  w=csv.DictWriter(f,fieldnames=z[0].keys());w.writeheader();w.writerows(z)
def miss(m,h,k):
 if k>m-h: return 0.
 return math.prod(1-k/(m-i) for i in range(h))
def solve(m,counts,k):
 t=math.floor(k);f=k-t
 val=sum(n*(1-miss(m,h,t)) for h,n in counts.items())
 return val if not f else (1-f)*val+f*sum(n*(1-miss(m,h,t+1))for h,n in counts.items())
R=read('source_raw');L=read('source_local')
P=read('parents','crosswalk');pairs=read('pairs','crosswalk')
qs=sorted(set(x['q']for x in L))
def curve(m,c):return [round(solve(m,c,m*i/100),9) for i in range(101)]
acc=[];by=[];add=[];budget=[];details=[];direct=[];groups=[];hist=[]
for q in qs:
 u=[x for x in R if x['q']==q];U=[z for z in u if z['N']]
 n=Counter(x['N']for x in U)
 b={x['N']for x in U if x['route']!='I'}
 loc={x['local']for x in L if x['q']==q and x['route']=='I'}
 h=defaultdict(set);tr=defaultdict(set);s=defaultdict(set);depth=set();both=set()
 for x in U:
  j=x['N'];tr[j].add(x['source']);s[j].add(x['route'])
  if x['route']=='I':
   assert x['local'] in loc
   h[j].add(x['local'])
 count=Counter(len(v)for j,v in h.items()if j not in b)
 assert len(n)==len(b)+sum(count.values())
 a=curve(len(u),Counter(n.values()));d=curve(len(loc),count)
 fixed=[r for r in u if r['route']=='I']
 e=curve(len(fixed),Counter(Counter(x['N']for x in U if x['route']=='I' and x['N']not in b).values()))
 hcov=defaultdict(set);matched=set()
 for x in pairs:
  if x['question']==q and x['status']=='채택' and x['archived_rating']in ('핵심 일치','부분 일치'):
   hcov[x['merged_id']].add(x['original_id']);matched.add(x['original_id'])
 for j in n:groups.append(dict(q=q,rep=j,raw_support=n[j],IFRplus_exclusive=int(j not in b),distinct_extra_IFRs=len(h[j]),tracks=len(tr[j]),adopted_matches=len(hcov[j])))
 for l,v in count.items():hist.append(dict(q=q,distinct_added_IFRs=l,reps_extra_only=v))
 for i in range(101):
  by.append(dict(q=q,pct=i,raw_expected=a[i],raw_total=len(n),added_by_IFR=d[i],added_by_raw=e[i],base_count=len(b),added_total=len(n)-len(b)))
 ids=sorted(x['merged_id']for x in P if x['question']==q and x['child_id'])
 assert set(ids)<=set(n)
 # Small exact set cover by dynamic programming, once per question.
 mincost={frozenset():0}
 for j in ids:
  for had,steps in list(mincost.items()):
   z=had|hcov[j];mincost[z]=min(steps+1,mincost.get(z,10**9))
 hits=Counter(Counter(h for j in ids for h in hcov[j]).values())
 for k in range(21):
  details.append(dict(q=q,k=k,actual_read=min(k,len(ids)),cards=len(ids),expect=solve(len(ids),hits,min(k,len(ids))),best=max(len(z)for z,v in mincost.items()if v<=k),full=len(matched)))
 # Track coverage from all subsets of t traces; identities are held fixed.
 for k in range(7):
  direct.append(dict(q=q,k=k,any=solve(6,Counter(map(len,tr.values())),k),only=sum(math.comb(6-len(v),k-len(v))/math.comb(6,k)for v in tr.values()if k>=len(v))))
assert len(groups)==1644 and len(qs)==20
for i in range(101):
 v=[x for x in by if x['pct']==i]
 acc.append(dict(pct=i,raw_expected=sum(x['raw_expected']for x in v),question_mean_pct=sum(x['raw_expected']/x['raw_total'] for x in v)*5,added_by_IFR=sum(x['added_by_IFR']for x in v),added_by_raw=sum(x['added_by_raw']for x in v),IFR_total=sum(x['base_count']+x['added_by_IFR']for x in v)))
for k in range(21):
 v=[x for x in details if x['k']==k]
 budget.append(dict(k=k,cards_read=sum(x['actual_read']for x in v),expected=sum(x['expect']for x in v),best=sum(x['best']for x in v),full=sum(x['full']for x in v)))
assert math.isclose(acc[-1]['raw_expected'],1644) and acc[0]['IFR_total']==1335 and acc[-1]['IFR_total']==1644
assert budget[-1]['full']==85 and budget[-1]['best']==85
for key,items in [('accumulation',acc),('per_case',by),('support',groups),('budget',budget),('per_case_budget',details),('track_sets',direct),('IFR_support',sorted(hist,key=lambda x:(x['q'],x['distinct_added_IFRs'])))]:save(key,items)
print('counts',len(R),len(U),len(groups),sum(x['raw_support']==1 for x in groups),sum(x['IFRplus_exclusive']and x['distinct_extra_IFRs']==1 for x in groups))
for x in [0,10,25,50,75,90,100]:print(x,*(round(v,2)for v in list(acc[x].values())[1:]))
for x in [1,2,3,4,5,8,10,15,20]:print(*budget[x].values())
for k in range(7):print('tracks',k,*[round(sum(x[z]for x in direct if x['k']==k),2)for z in ['any','only']])

