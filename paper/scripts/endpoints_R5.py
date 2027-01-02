"""Reconstruct the R5 endpoint tables from the frozen project, using only the standard library.
Run python -B verification/endpoints_R5.py ROOT > result.json. Do not use -O.
No API, repository writes or new judgement calls.
"""
from pathlib import Path
import sys,csv,json,hashlib
from collections import defaultdict,Counter
E=Path(sys.argv[1])/'evaluations';J=E/'AB/_judging';A=J/'all/analysis'
def rows(p):return list(csv.DictReader(open(p,encoding='utf-8-sig')))
def lines(p):return [json.loads(t) for t in open(p,encoding='utf-8-sig')]
def obj(p):return json.load(open(p,encoding='utf-8-sig'))
def orders(d,stage):
 return [(r['order_id'],obj(d/'answers'/(r['order_id']+'.json'))) for r in rows(d/'orders.csv') if r['stage']==stage and r['outcome'].startswith('accepted')]
runs={(x['question'],x['run']):x for x in rows(A/'runs.csv') if x['set']=='as planned'}
qs=sorted({q for q,c in runs})
lab={(x['question'],k):x['principle'] for x in rows(A/'principles.csv') for k in x['keys'].split()}
desc={(x['question'],x['principle']):x['statement'] for x in rows(A/'principles.csv')}
offered={};info={};dirs={};raws={};cov={};wk={}
for q in qs:
 w,=J.glob('*/work/'+q+'/v1');wk[q]=w
 for f,h in obj(w/'private/lock.json')['files'].items():assert hashlib.sha256((w/f).read_bytes()).hexdigest()==h
 km=rows(w/'private/key_map.csv')
 for z,c in runs:
  if z!=q:continue
  u=w/'inputs'/c
  byid={r['solution_id']:r for r in lines(u/'solutions.jsonl')}
  if c!='BASE':
   d,=(E/'runs').glob('*'+runs[q,c]['run_id']);dirs[q,c]=d
   raws[q,c]={r['ref']:r for r in lines(u/'solutions.jsonl.raw.jsonl')}
   cov[q,c]=rows(u/'solutions.jsonl.coverage.csv')
   sel={s for order,rec in orders(d,'연구할 해법 고르기') for s in rec['selected']}
   offered[q,c]={z['solution_id'] for z in rows(J/'all/offered'/runs[q,c]['run_id']/'solutions.jsonl.offered.csv') if z['offered']=='1'}
   off={t['solution_id']:t['server_id'] for t in rows(J/'all/offered'/runs[q,c]['run_id']/'solutions.jsonl.offered.csv')}
  for r in km:
   if r['run']!=c:continue
   t=byid[r['solution_id']];t['p']=lab.get((q,r['key']),None);t['key']=r['key']
   if c!='BASE':t['chosen8']=off[t['solution_id']] in sel
  info[q,c]=byid
def pg(q,c):
 g=defaultdict(list)
 for r in info[q,c].values():
  if r['p']:g[r['p']].append(r)
 return g
def kind(rs,field='origin'):
 s={r[field] for r in rs}-{'known_only'}
 return 'known_only'if not s else next(iter(s)) if len(s)==1 else 'unknown' if 'unknown'in s else 'both'

from itertools import product
from statistics import mean,median
def stats(x):
 n=len(x)
 boot=sorted(sum(t)/n for t in product(x,repeat=n))
 m=len(boot)
 p=sum(abs(sum(a*b for a,b in zip(x,s)))>=abs(sum(x))for s in product([-1,1],repeat=n))/2**n
 return dict(d=x,mean=mean(x),median=median(x),positive=sum(i>0 for i in x),negative=sum(i<0 for i in x),p=p,interval=[boot[m//40],boot[m-1-m//40]],omit_004_007=mean(a for a,q in zip(x,qs)if q not in ('Q-004','Q-007')),leave_one_out=[(sum(x)-a)/(n-1)for a in x])
def difs(z):
 a,b,c,d=z
 return [(a+b-c-d)/2,(a+c-b-d)/2,a-b-c+d,a-d,a-b,c-d,a-c,b-d]
def opdata(path):return {v['question']:v for v in rows(E/path)}
tracks=opdata('TRACK-COUNTS/per_question.csv')
proc=opdata('POPULATION-CHECK/review_completion.csv')
summary=opdata('SUMMARY-COVERAGE/summary_coverage_per_question.csv')
op={}
for q,t in tracks.items():
 u=proc[q]
 assert int(t['raw_ideas'])==int(t['merge_input'])==int(t['engineering'])+int(t['business'])
 if q=='Q-018':
  assert int(t['unique_after_merge'])==524 and u['group']=='outside'
  continue
 assert u['group']=='population'
 op[q]=list(map(int,[t['raw_ideas'],t['unique_after_merge'],u['review_input'],u['review_success'],summary[q]['candidates'],summary[q]['summary']]))
assert len(op)==20 and list(map(sum,zip(*op.values())))==[43273,1644,1619,1566,1565,60]
metrics=defaultdict(dict)
perq={}; provenance=defaultdict(Counter);traces=[];only=[]
for q in qs:
 vd={v['key']:v for v in rows(wk[q]/'tables/verdicts.csv')}
 perq[q]={}
 for c in 'ABCD':
  g=pg(q,c);z=info[q,c];vs=list(z.values())
  assert len(vs)==len(set(r['key'] for r in vs))==int(runs[q,c]['solutions'])
  assert sum(r['chosen8'] for r in vs)==8
  for r in vs:
   v=vd[r['key']]
   assert v['run']==c and r['solution_id']==v['solution_id'] and v['origin']==r['origin']
   assert (sum([v[a+'_r'+str(i)] for a in 'GCM']==['1','1','2'] for i in (1,2,3))>=2)==(v['useful']=='1')==bool(r['p'])
   if c in 'AC':
    h=provenance[c+'_'+r['origin']]
    for key,flag in [('N',1),('Y',bool(r['p'])),('offered',r['solution_id'] in offered[q,c]),('selected',r['chosen8']),('selected_Y',r['chosen8'] and bool(r['p']))]:
     h[key]+=int(flag)
    if r['origin']=='added':
     h['M2_majority']+=int(sum(v['M_r'+str(i)]=='2' for i in (1,2,3))>=2)
     if r['p']:
      p=r['p']
      traces.append([q,c,r['key'],p,r['solution_id'],r['raw_refs'],r['solution_id'] in offered[q,c],r['chosen8'],kind(g[p]),p in pg(q,{'A':'B','C':'D'}[c])])
      if kind(g[p])=='added':only.append(traces[-1])
  vals=[len(vs),sum(bool(r['p'])for r in vs),len(g),sum(any(r['chosen8'] for r in rs)for rs in g.values())]
  assert vals[1:3]==[int(runs[q,c][k])for k in ['useful_solutions','useful_principles']]
  perq[q][c]=vals
assert len(traces)==8 and len(only)==5 and all(r[6] and not r[7]for r in traces) and sum(r[-1]for r in only)==1
for j,k in enumerate(['N','V','U','U8']):
 x=[[perq[q][c][j]for c in 'ABCD']for q in qs]
 metrics[k]['totals']=list(map(sum,zip(*x)))
 metrics[k]['contrasts']={z:stats(list(col))for z,col in zip(['R','L','I','A-D','A-B','C-D','A-C','B-D'],zip(*map(difs,x)))}
overlap={}
for a,b in ('AB','CD','AC','BD'):
 x=[(set(pg(q,a)),set(pg(q,b)))for q in qs]
 overlap[a+b]=[[len(i-j),len(i&j),len(j-i)]for i,j in x]
repeat={q:[len(info[q,c])for c in ('A','A_r2')] for q in qs if (q,'A_r2') in runs}

import re
def build(q,c,order=None):
 d=dirs[q,c];pr,=orders(d,'문제 재정의')[0][1]['problems']
 resp=sorted(orders(d,'자원과 범위 분석'))
 assert len([x for x in re.split('[;；]',pr['key_problem'])if x.strip()])==len(resp)
 inv={};by={};occ=[];scs={};xx=0
 for idx in order if order is not None else range(len(resp)):
  o,v=resp[idx];loc={}
  def put(par,dep,name,cond,basis,well):
   k=par,dep,' '.join(name.split()).lower()
   if k not in by:
    code=by[k]='ENV-S1-R'+str(1+len(by))
    inv[code]=(dep,name,par,well,cond,basis)
   return by[k]
  for y in sorted(v['resource_catalog'],key=lambda x:x['depth']):
   i,n,dep=y['resource_id'].strip(),y['name'].strip(),y['depth'];par=loc.get(y['parent_id'].strip())if dep else None
   if par and inv[par][0]!=dep-1:par=None
   good=not dep or bool(par and inv[par][3]);cond=y['basis']=='conditional' or (dep and not par) or bool(par and inv[par][4])
   code=put(par,dep,n,cond,y['basis'],good)
   loc.setdefault(i,code);loc.setdefault(n,code)
   if dep==2:occ.append((o,i,code,good))
  for n in [pr['system']]+re.split('[;；]',pr['resource']):
   n=n.strip()
   if n and n not in loc:loc[n]=put(None,0,n,False,'explicit',True)
  for ps in v['problem_sets']:
   for s in sorted(ps['scopes'],key=lambda x:x['scope_level']!='TARGET'):
    xx+=1;scs['S'+str(xx)]={loc[x] for x in s['resource_ids'] if x in loc}
 return inv,occ,scs
def ids(r):
 return {s.strip() for s in r['item'].get('uses_resources',[]) if re.fullmatch(r'ENV-S1-R[1-9]\d*',s.strip())}

def mapp(q,c):
 mp={}
 for o,v in orders(dirs[q,c],'문제 확장 분석'):
  ma={r['mapping_id']:r['resource_ids'] for r in v['resource_mappings']}
  for p in v['local_problems']:
   k=p['local_problem_id']
   if k.endswith('-IFR0'):k=k[:-5]
   mp[k]=set(z for m in p['mapping_ids']for z in ma.get(m,[]))
 return mp

# Restore IDs from the first accepted pre-analysis in problem-number order.
# The conservative score requires an exact ID, no substring, alias or guessed row.
def checkdepth(q,c):
 inv,occ,sc=build(q,c)
 valid={x for x,y in inv.items()if y[0]==2 and y[3]}
 matched=set().union(*sc.values())
 maps=mapp(q,c)
 raw=raws[q,c]
 u={k:ids(v) for k,v in raw.items()}
 hits={k:v&valid for k,v in u.items() if v&valid}
 ok={k:v&maps.get(raw[k]['row'],set()) for k,v in hits.items() if v&maps.get(raw[k]['row'],set())}
 good={k:v&matched for k,v in ok.items() if v&matched}
 assert all(i in inv for k,v in u.items()for i in v) or c not in ('A','C')
 def count(tags):
  used=set().union(*tags.values())
  s=[r for r in info[q,c].values() if set(r['raw_refs'])&tags.keys()]
  return dict(resources=len(used),raw=len(tags),reps=len(s),useful=sum(bool(r['p'])for r in s),all_raw_tagged=sum(set(r['raw_refs'])<=tags.keys() for r in s),additional=sum(r['origin']=='added'for r in s),original=sum(r['origin']=='original'for r in s),both=sum(r['origin']=='both'for r in s),selected=sum(r['chosen8'] for r in s))
 same={k:v & sc.get(raw[k]['row'].split('-IFR')[0],set())for k,v in good.items()}
 same={k:v for k,v in same.items()if v}
 ans=dict(same_scope=count(same),nlocal=len(occ),valid_local=sum(t[3] for t in occ),distinct=len(valid),scope_any=len(matched&valid),raw=len(raw),raw_with_ids=sum(bool(x)for x in u.values()),unknown=sum(bool(x-set(inv))for x in u.values()),refs=count(hits),mapping=count(ok),strict=count(good),nonconditional=count({k:{i for i in v if not inv[i][4]} for k,v in good.items() if any(not inv[i][4] for i in v)}),explicit=count({k:{i for i in v if not inv[i][4]and inv[i][5]=='explicit'} for k,v in good.items() if any(not inv[i][4]and inv[i][5]=='explicit'for i in v)}))
 links={}
 for r in info[q,c].values():
  take={k:sorted(good[k]) for k in r['raw_refs']if k in good}
  if take:links[r['solution_id']]=take
 return ans,links
depth={}; depth_links={}
for c in 'ABCD':
 depth[c]={};depth_links[c]={}
 for q in qs:depth[c][q],depth_links[c][q]=checkdepth(q,c)

for c in 'AC':
 for q in qs:
  byref={r['ref']:r for r in cov[q,c]}
  assert len(byref)==len(cov[q,c])==len(raws[q,c])
  for k,row in byref.items():
   assert row['row']==raws[q,c][k]['row']
   if row['solutions']:assert k in info[q,c][row['solutions']]['raw_refs']
   else:assert row['status']=='excluded in grouping'
  for r in info[q,c].values():
   assert all(byref[k]['solutions']==r['solution_id'] for k in r['raw_refs'])
   types={'-IFR' in raws[q,c][k]['row'] for k in r['raw_refs']}
   assert types and ('both' if len(types)==2 else 'added' if True in types else 'original')==r['origin']
for q in qs:
 assert build(q,'A')[0]==build(q,'B')[0]
 assert build(q,'C')[0]==build(q,'D')[0]
 assert not depth['C'][q]['distinct'] and not depth['D'][q]['distinct']
 g=pg(q,'A');v=set(pg(q,'C'))
 depth['A'][q]['A_only_U']=sorted(set(g)-v)
 depth['A'][q]['A_only_linked_U']=sorted(p for p in set(g)-v if any(r['solution_id']in depth_links['A'][q]for r in g[p]))
assert build('Q-013','A')[0]['ENV-S1-R61'][1]=='저전력 펌웨어 및 슬립 모드'
assert build('Q-001','A')[0]['ENV-S1-R37'][1]=='항침식 코팅'
assert build('Q-001','A')[0]['ENV-S1-R35'][1]=='강도/경도'
for q in qs:
 assert all(t['unknown']==0 for t in (depth[c][q]for c in 'ABCD'))
assert sum(x['strict']['reps']for x in depth['A'].values())==122


print(json.dumps(dict(depth=depth,depth_links=depth_links,operational=op,median_N=median(z[1]for z in op.values()),Q018=tracks['Q-018'],per_question=perq,metrics=metrics,provenance=provenance,traces=traces,overlap=overlap,repeat=repeat),indent=2,ensure_ascii=False))
