"""Run after analyze.py. No network, no new ratings. Python 3.10+."""
from pathlib import Path
import csv,json,sys
from collections import Counter,defaultdict
base=Path(__file__).resolve().parent
dest=Path(sys.argv[1]) if len(sys.argv)>1 else base/'results'
def read(p):
 with open(p,encoding='utf-8-sig')as fh:return list(csv.DictReader(fh))
def write(n,rows):
 with open(dest/(n+'.csv'),'w',newline='',encoding='utf-8-sig')as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
branches=[];targets=[];paths=[];metrics=[];people=[]
for folder in sorted(base.glob('Q-???')):
 q=folder.name
 def data(name):
  with open(folder/(name+'.jsonl'),encoding='utf8') as f:return [json.loads(x) for x in f]
 problems={x['problem_id']:x['output']['category']for x in data('02_problems')}
 r=data('07_raw');rep=data('09_representatives')
 assert all(problems[x['problem_id']]=={'S':'eng','B':'biz'}[x['scope_id'][0]]for x in r)
 for cat in ['eng','biz']:
  rr=[x for x in r if problems[x['problem_id']]==cat]
  cc=Counter(x['source']for x in rr)
  branches.append(dict(q=q,branch=cat,raw=len(rr),N=sum(x['category']==cat for x in rep),**{t:cc[t]for t in ['PC','TC','SU_FIELD','TREND','KNOWN','TRIMMING']}))
 for x in rep:
  paths.append((q,x['unique_id']))
locs=read(dest/'locals.csv')
for (q,t),z in __import__('itertools').groupby(sorted(locs,key=lambda r:(r['q'],r['target'])),key=lambda r:(r['q'],r['target'])):
 l=list(z)
 targets.append(dict(q=q,target=t,additional=int('-ALT'in t),local=len(l),depth2_map=sum(int(x['depth2_in_mapping'])>0 for x in l),depth2_retained=sum(int(x['N_d2'])>0 for x in l)))
write('branches',branches);write('targets',targets)
reps=read(dest/'representatives.csv')
m={(x['q'],x['representative']):x for x in reps if x['q']!='Q-018'}
assert set(paths)=={(x['q'],x['representative'])for x in reps}
a=defaultdict(list);links=defaultdict(set)
for p in read(base/'pairs.csv'):
 k=p['question'],p['merged_id'];r=m[k];a[k].append(p['archived_rating'])
 j=p['question'],p['original_id'],p['status'];links[j]
 if p['archived_rating'] in ['핵심 일치','부분 일치']:links[j].add(k)
assert a.keys()==m.keys()
for k,l in a.items():
 r=m[k];r['match']=next((s for s in ['핵심 일치','부분 일치','보류','미판정']if s in l),'비대응')
 metrics.append({x:v for x,v in r.items()if x!='source_ids'})
for (q,n,s),l in links.items():
 people.append(dict(q=q,original_id=n,status=s,matched=len(l),extra_only=sum(m[k]['origins']=='extra_only' for k in l),extra_any=sum(m[k]['origins']in ['extra_only','mixed']for k in l),depth2=sum(int(m[k]['depth2_strict'])>0 for k in l),depth2_added=sum(int(m[k]['depth2_added_raw'])>0 for k in l)))
write('matched',metrics);write('human',people)
assert len(reps)==2168 and len(targets)==318 and len(people)==210
print(len(branches),len(targets),len(reps),len(people))
