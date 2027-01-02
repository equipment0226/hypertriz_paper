"""Usage: python -B verification/modules_R5_1.py REPO EXTRACTED_STAGES OUTPUT
Read stored reports, workers, merge membership and votes. No inference or database calls."""
import sys,math,html,re,csv,json
from collections import defaultdict,Counter
from pathlib import Path
R,d,out=map(Path,sys.argv[1:4]);out.mkdir(exist_ok=True,parents=True);m=R/'evaluations/MA'
def read(p):return list(csv.DictReader(p.open(encoding='utf-8-sig')))
def save(n,z):
 with (out/(n+'.csv')).open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(z[0]));w.writeheader();w.writerows(z)
def lines(p):return [json.loads(s) for s in p.open() if s.strip()]
def H(w):
 p=[n/sum(w) for n in w if n];return -sum(a*math.log2(a) for a in p)
inv={x['question']:x for x in read(m/'inventory_counts.csv')if x['question'].startswith('Q-') and x['question']!='Q-018'}
lane={};level={};data=[];per=[];allw=Counter();balance=Counter();table=Counter();wcounts=Counter()
for q,r in inv.items():
 p=d/q
 doc=(R/q/(q+'_totalreport.html')).read_text(encoding='utf-8')
 counts=Counter();cards=set()
 for row in doc.split('<details class="hx-child-card"')[1:]:
  cid=re.search('data-child-id="([^"]+)"',row)[1]
  assert cid not in cards;cards.add(cid)
  up=Counter()
  for k,t in re.findall(r'<dt class="hx-clean-label">(.*?)</dt><dd class="hx-clean-value">(.*?)</dd>',row,re.S):
   ky=html.unescape(re.sub('<.*?>','',k)).strip()
   name={'Cases from Other Fields':'cases','Scientific and Business Effects Used':'effects'}.get(ky)
   if not name:continue
   for u in t.split('<div class="hx-field-continuation">'):
    v=html.unescape(re.sub('<.*?>','',u)).strip()
    if v:up[name]+=1;counts['general']+=int(name=='cases'and v.endswith('일반 지식)'))
  counts.update(up);counts['solutions_with_cases']+=int(bool(up['cases']));counts['solutions_with_effects']+=int(bool(up['effects']))
  counts['both']+=int(bool(up['cases'])and bool(up['effects']))
 counts['final_solutions']=len(cards)
 for k in ['solutions_with_effects','solutions_with_cases','effects','cases','final_solutions']:assert counts[k]==int(r[k]),(q,k,counts[k],r[k])
 assert counts['general']==int(r['cases_marked_general_knowledge'])
 probs=lines(p/'02_problems.jsonl')
 for i,v in enumerate(probs,1):lane['problem|'+q+'|P'+str(i)]=v['output']['category']
 for field in ('eng','biz'):
  for v in lines(p/('04_scope_'+field+'.jsonl')):level['scope|'+q+'|'+v['scope_id']]=v['scope_level']
 s={x['idea_id']:x['source'] for x in lines(p/'07_raw.jsonl')}
 units=lines(p/'08_merge.jsonl')[0]['output']['unique_ideas']
 reps=lines(p/'09_representatives.jsonl')
 assert len(reps)==len(units)
 w=Counter();single=Counter();used=Counter()
 for a,u in zip(reps,units):
  t={s[k] for k in u['merged_idea_ids']};assert t
  for k in t:w[k]+=1/len(t);single[k]+=int(len(t)==1);used[k]+=1
 assert abs(sum(w.values())-len(reps))<1e-7
 for k in sorted(w):per.append(dict(q=q,track=k,raw=list(s.values()).count(k),any=used[k],only=single[k],share=w[k],bits=H(w.values()),normalized=H(w.values())/math.log2(6)))
 allw.update(w);balance.update(counts)
 workers=read(R/q/'logs/late_stage_workers.csv')
 for name in ['FOS Bot','Effect Bot','Deep research1']:
  z=[i for i in workers if i['agent']==name];assert len(z)==len(reps) and {i['solution_id']for i in z}=={a['unique_id']for a in reps}
  counts[name]=sum(i['status']=='completed'for i in z)
  wcounts[name]+=counts[name]
 data.append(dict(q=q,N=len(reps),**{k:counts[k]for k in ['final_solutions','cases','effects','general','solutions_with_cases','solutions_with_effects','both','FOS Bot','Effect Bot','Deep research1']}))
print('population',balance,wcounts)
print('share',[(k,round(v,2),round(v/16.44,2)) for k,v in allw.items()],H(allw.values()),H(allw.values())/math.log2(6),2**H(allw.values()))
save('reports_workers',data);save('track_attribution',per)
mode=[];matrix=[];ps=[];votecheck=[]
for root,sub in [(m,m/'results/regular20'),(m/'ma04b',m/'ma04b/results')]:
 b=root!=m
 vs=defaultdict(list)
 for n in range(1,4):
  for v in read(root/('verdict_tables/round%d.csv'%n)):
   if v.get('used','yes')!='yes':continue
   for k,x in v.items():
    if x and k not in ('batch_id','key','id','kind','group','used'):vs[v['id'],k].append(x)
 vv=defaultdict(dict);kinds=defaultdict(set)
 for r in read(root/'merged/merged.csv'):
  if r['q']=='Q-018':continue
  k=r['id'];l=r.get('criterion','same');values=vs[k,l]
  assert values==r['votes'].split(),(k,l,values,r['votes'])
  n=Counter(values);c=next((v for v,t in n.items()if t>=2),None)
  if c is None:c=sorted(values)[(len(values)-1)//2] if len(values)>=2 and not(len(values)==2 and r.get("module")=="MA-05") and l not in ('lane','level') else 'no result'
  assert c==r['verdict'],(k,l,values,c,r['verdict'])
  vv[k][l]=c;kinds[r['kind']].add(k)
  votecheck.append(dict(module=r.get('module','MA-04b'),id=k,kind=r['kind'],criterion=l,votes=' '.join(values),verdict=c))
 def pred(k,label):
  v=vv[k]
  if label.startswith(('lane =','level =')):
   a=label.split()[0];x=v[a]
   if x=='no result':return None
   return int(x==(lane if a=='lane'else level)[k] or (' or ' in label and x in ('both','unclear')))
  if 'same' in v:
   if v['same']=='no result':return None
   return int(int(v['same']) in {'same solution':[2],'different':[0],'same or overlapping':[1,2],'different or overlapping':[0,1]}[label])
  fields={'goal kept':'goal_kept','fixed conditions kept':'fixed_kept','nothing added':'no_added','all harms covered':'coverage','coherent and relevant':'region relevant','coherent region':'region','ideal fits problem':'ideal_ok','both':'grounded ideal_ok','relevant and transfer sound':'relevant transfer_ok','transfer sound':'transfer_ok','really another field':'cross_field','all three':'relevant transfer_ok cross_field' if 'cross_field'in v else 'relevant consistent principle_ok','relevant and used consistently':'relevant consistent','a general effect, not a design step':'is_effect','used consistently':'consistent','principle stated correctly':'principle_ok','useful (G1 C1 M2)':'G C M','goal':'G','conditions':'C','mechanism sound':'M'}.get(label,label).split()
  vals=[None if v[l]=='no result' else int(int(v[l]) >= (2 if l in ('coverage','M')else 1))for l in fields]
  return 0 if 0 in vals else None if None in vals else 1
 if not b:
  for q in inv:
   keys=[k for k in lane if k.split('|')[1]==q]
   a=sum(lane[k]=='biz'for k in keys);j=sum(vv[k]['lane']=='biz'for k in keys)
   mode.append(dict(q=q,total=len(keys),eng=len(keys)-a,biz=a,judge_eng=len(keys)-j,judge_biz=j,agree=sum(lane[k]==vv[k]['lane'] for k in keys),domain_match=int({lane[k]for k in keys}=={vv[k]['lane']for k in keys}),faithful=sum(vv[k]['faithful']=='1'for k in keys)))
  print('domains',[(r['q'],r['total'],r['biz'],r['judge_biz']) for r in mode if r['biz']])
 mat=read(sub/'matrices.csv')
 for r in mat:matrix.append({k:r[k]for k in ['table','caption','row','column','n']})
 for r in read(sub/'precision.csv'):
  z=Counter(pred(k,r['outcome'])for k in kinds[r['kind']])
  assert (z[1],z[1]+z[0],z[None])==(int(r['yes']),int(r['n']),int(r['no_result'])),(r['outcome'],r['kind'],z,r['yes'],r['n'])
  ps.append({k:r[k]for k in ['module','kind','outcome','yes','n','precision_pct','no_result','questions','boot_low','boot_high','weighted_pct','question_mean_pct','low_agreement']})
assert len(ps)==72 and len(lane)==63
save('domains',mode);save('audit_votes',votecheck);save('rates',ps);save('matrices',matrix)
save('ranking',read(m/'results/regular20/ranking_summary.csv'))
print('reconciled',len(ps),len(votecheck),len(matrix))

