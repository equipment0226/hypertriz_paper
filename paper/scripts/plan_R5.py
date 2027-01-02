"""Run with python verification/plan_R5.py REPOSITORY > plan_R5.json. Python >=3.10, openpyxl. No calls."""
from pathlib import Path
from collections import Counter
import sys,csv,hashlib,json,statistics,math,random,openpyxl
root=Path(sys.argv[1]);E=root/'evaluations';J=E/'AB/_judging';A=J/'all/analysis'
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def csvr(p):
 with open(p,encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def norm(x):return (x or '').replace('\r\n','\n').strip()
wb=openpyxl.load_workbook(sys.argv[2] if len(sys.argv)>2 else root/'total evalset.xlsx',read_only=True,data_only=True)
sheet={r[0].replace('Q','Q-'):r[3:6]for r in list(wb.worksheets[0].values)[1:]if r[0]}
s=read(E/'_protocol/sample.json');ordered=sorted(s['final_reviewed_ideas'],key=lambda x:(s['final_reviewed_ideas'][x],x))
g=random.Random(s['seed']);qq=g.sample(ordered[:10],3)+g.sample(ordered[10:],3);g.shuffle(qq);assert qq==s['run_order']
el={x['run_id']:x for x in csvr(E/'AB/eligibility/eligibility.csv')}
plan=[x for x in csvr(A/'runs.csv')if x['set']=='as planned']
rid={(x['question'],x['run']):x['run_id']for x in plan}
el.pop("single call")
assert len(el)==len(list((E/'runs').glob('*/run.json')))==35
pool={x['run_id']for x in plan if x['run']!='BASE'}
assert pool=={k for k,v in el.items()if v['selected']=='selected'}and len(pool)==26
trials=[];records=[];hashes=0
for f in sorted((E/'runs').glob('*/run.json')):
 r=read(f);k=r['run_id'];e=el[k];q=e['question'];c=e['condition'];d=f.parent;z=read(d/'compliance.json')
 assert norm(sheet[q][0])==norm(r['question_text']) and norm(sheet[q][2])==norm(r['constraints_text'])
 os=csvr(d/'orders.csv');ok=[x for x in os if x['outcome']=='accepted']
 assert len(os)==len(set(x['order_id'] for x in os))
 record=dict(q=q,arm=c,rep=e['repeat'],attempt=e['attempt'],id=k,selected=k in pool,reason=e['why_discarded'],issued=len(os),accepted=len(ok),failed=sum(x['outcome']=='failed'for x in os),unsettled=sum(x['outcome']=='not_answered'for x in os))
 trials.append(record)
 if k not in pool:continue
 assert all(z[j]['verdict']=='pass'for j in ['completion','input','models','settings','helper_tools'])
 rr=z.get('replay')or {};answers={x['order_id']:read(d/'answers'/(x['order_id']+'.json'))for x in ok}
 if rr.get('compared'):
  assert rr['source_run']==rid[q,'C' if c=='D' else 'A']
  assert all(i in answers for item in rr['entries']for i in item['order_ids'])
  assert sum(x['identical']for x in rr['entries'])==rr['identical']
  assert rr['compared']-rr['identical']==int((q,c)==('Q-004','D'))
 def items(st,key):return [v for x in ok if x['stage']==st for v in answers[x['order_id']][key]]
 res=items('자원과 범위 분석','resource_catalog');loc=items('문제 확장 분석','local_problems')
 d2=sum(int(x['depth'])==2 for x in res);extra=sum(not t.get('is_original_ifr')for t in loc)
 if c in 'CD':assert d2==0
 a=read(d/'summary.json');assert d2==a['resources']['depth_2'] and len(loc)==a['expansion']['local_problems']
 record.update(d2=d2,local=len(loc),extra=extra,raw=a['raw_ideas']['total'],families=a['merging']['families_final_level'],replay=rr.get('compared',0),same=rr.get('identical',0),source=rr.get('source_run',''),note=e['flags'])
idx={t['id']:t for t in trials}
for q in qq:
 w,=J.glob('*/work/'+q+'/v1')
 for f,h in read(w/'private/lock.json')['files'].items():
  assert hashlib.sha256((w/f).read_bytes()).hexdigest()==h;hashes+=1
 vr=csvr(w/'tables/verdicts.csv');pr={k:r['principle']for r in csvr(A/'principles.csv') if r['question']==q for k in r['keys'].split()}
 b=csvr(w/'inputs/BASE/verification.csv');assert len(b)==20 and all(t['pass']=='1'for t in b)
 for x in [z for z in plan if z['question']==q]:
  c=x['run'];k=x['run_id'];v=[t for t in vr if t['run']==c]
  src=[json.loads(line) for line in open(w/'inputs'/c/'solutions.jsonl',encoding='utf8')]
  assert len(src)==len(v)==len(set(t['solution_id']for t in v))==int(x['solutions'])
  assert set(t['solution_id']for t in src)==set(t['solution_id']for t in v)
  keys={t['key']for t in v if sum([t[a+'_r'+str(i)]for a in 'GCM']==['1','1','2']for i in (1,2,3))>=2}
  U=len({pr[t]for t in keys});assert len(keys)==int(x['useful_solutions'])and U==int(x['useful_principles'])
  o=None
  if c!='BASE':
   off=csvr(J/'all/offered'/k/'solutions.jsonl.offered.csv');o=sum(t['offered']=='1'for t in off);assert len(off)==len(v)
  records.append(dict(question=q,run=c,N=len(v),V=len(keys),U=U,offered=o,**idx.get(k,{})))
def contrast(t):
 z=[t[q]for q in qq if q in t];n=sum(a!=0 for a in z);m=min(sum(a>0 for a in z),sum(a<0 for a in z))
 return [statistics.mean(z),statistics.median(z),min(1,2*sum(math.comb(n,i) for i in range(m+1))/2**n)]
stats={}
for t in ['U','V','N','offered']:
 a={q:{z['run']:z[t] for z in records if z['question']==q} for q in qq}
 for n,fn in [('depth',lambda A,B,C,D:(A+B-C-D)/2),('local',lambda A,B,C,D:(A+C-B-D)/2),('inter',lambda A,B,C,D:A-B-C+D)]:
  stats[t+'_'+n]=contrast({q:fn(*(a[q][i]for i in 'ABCD'))for q in qq})
files=['_protocol/PROTOCOL.md','_protocol/AMENDMENT-01.md','DEVIATIONS.md','AB/_judging/JUDGE_PROTOCOL.md','MA/PROTOCOL.md','CT-01/PROTOCOL.md']
print(json.dumps(dict(protocol_hashes={p:hashlib.sha256((E/p).read_bytes()).hexdigest()for p in files},hashchecks=hashes,order=qq,trials=trials,records=records,stats=stats),ensure_ascii=False,indent=2))
