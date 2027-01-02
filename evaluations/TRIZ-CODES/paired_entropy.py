"""Question-wise diagnostic from counted records. Python 3.10+."""
import csv,math,random,sys,statistics
from pathlib import Path
from collections import Counter,defaultdict
d=Path(sys.argv[1]);r=random.Random(107)
def read(name):return list(csv.DictReader((d/name).open(encoding='utf-8-sig')))
a=defaultdict(Counter)
for row in read('question_codes.csv'):
 if row['domain']=='all':a[row['question'],row['family']][row['code']]=int(row['ideas'])
def H(c):
 n=sum(c.values());return -sum((v/n)*math.log2(v/n)for v in c.values())
def small(c,b):
 x=list(c.elements())
 if len(x)==b:return H(c)
 return statistics.mean(H(Counter(r.sample(x,b))) for _ in range(500))
def tag(c):
 return '/'.join(k for k,v in c.items()if v==max(c.values()))
def wt(c):
 return sum(sorted(c.values(),reverse=True)[:5])/sum(c.values())*100
res=[['question','n_equal','TC_bits','PC_bits','TC_equal_bits','PC_equal_bits','TC_top5_pct','PC_top5_pct','TC_first','PC_first','SF_first','TRIM_first','TD_first','KNOWN_first']]
for q in sorted(set(i for i,j in a)):
 t=a[q,'TC'];p=a[q,'PC'];n=min(sum(t.values()),sum(p.values()))
 res.append([q,n,*[round(z,6) for z in [H(t),H(p),small(t,n),small(p,n),wt(t),wt(p)]],*[tag(a[q,g])if a[q,g] else ''for g in ['TC','PC','SF','TRIM','TD','KNOWN']]])
with (d/'paired.csv').open('w',encoding='utf-8-sig',newline='')as f:csv.writer(f,lineterminator='\n').writerows(res)
assert len(res)==21
print('n under PC < TC',*[sum(s[i]>s[i+1]for s in res[1:])for i in [2,4]])
print('top5 PC > TC',sum(s[7]>s[6]for s in res[1:]))
print('median effective and concentration',*[round(statistics.median((2**s[i]if i<=5 else s[i])for s in res[1:]),2)for i in range(2,8)])
