"""Aggregate incidence, not a one-to-one match. Requires crosswalk/{parents,human,pairs}.csv."""
from pathlib import Path
from collections import Counter,defaultdict
import json,csv,statistics as stat,sys
root=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).parent/'crosswalk'
def csvrows(name):
 with (root/(name+'.csv')).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
humans=csvrows('human'); parents=csvrows('parents'); pairs=csvrows('pairs')
def h(x):return (x["question"],x["original_id"])
def a(x):return (x["question"],x["merged_id"])
H={h(x):x for x in humans};A={a(x):x for x in parents}
assert len(A)==1644 and len(H)==210 and len(set((h(x),a(x))for x in pairs))==len(pairs)==18026
assert all(h(x)in H and a(x)in A and H[h(x)]['status']==x['status'] and A[a(x)]['child_id']==x['child_id']for x in pairs)
def result(pp):
 stats=Counter();links=defaultdict(list); back=defaultdict(list)
 for x in pp:
  links[h(x)].append(x);back[a(x)].append(x)
  stats['edges']+=x['archived_rating']in ('핵심 일치','부분 일치')
  stats['strict_edges']+=x['archived_rating']=='핵심 일치'
 for prefix,groups in [('human',links),('AI',back)]:
  for key,g in groups.items():
   c=Counter(x['archived_rating']for x in g)
   level='strict' if c['핵심 일치'] else 'partial' if c['부분 일치'] else 'missing' if c['미판정'] else 'hold' if c['보류'] else 'none'
   stats[prefix]+=1;stats[prefix+'_'+level]+=1
   if c['보류']:stats[prefix+'_any_hold']+=1
   if c['핵심 일치']+c['부분 일치']>1:stats[prefix+'_multi']+=1
   if level in ('strict','partial'):stats[prefix+'_hit']+=1
 return dict(stats)
qs=sorted(set(x[0] for x in A))
out={t:result([x for x in pairs if x['status']in tags])for t,tags in [('all',('채택','제안','기각')),('non_rejected',('채택','제안')),('adopted',['채택']),('proposed',['제안']),('rejected',['기각'])]}
for tag in ('original','added','biz','eng'):
 out[tag]=result([x for x in pairs if tag in (A[a(x)]['representative_route'],A[a(x)]['domain'])])
out['items']={}
for q in qs:
 s=[x for x in pairs if x['question']==q]
 z=result(s);z['adopted']=result([x for x in s if x['status']=='채택'])
 out['items'][q]=z
assert sum(z['human_hit'] for z in out['items'].values())==133
r=[z['AI']/z['human']for z in out['items'].values()]
out['comparisons']={'AI_above':sum(x>1 for x in r),'median_ratio':stat.median(r),'min_ratio':min(r),'max_ratio':max(r)}
print(json.dumps(out,indent=2,ensure_ascii=False))
