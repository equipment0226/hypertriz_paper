"""Offline recount of TRIZ labels on archived stage 07 and 08. Python >=3.10."""
import csv,hashlib,tarfile,math,json,sys,re
from collections import Counter,defaultdict
from pathlib import Path
BASE=Path(sys.argv[1])/'evaluations'/'RAILWAY-STAGES'
out=Path(sys.argv[2]);out.mkdir(exist_ok=True,parents=True)
def write(n,data):
 with (out/n).open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.writer(f,lineterminator='\n');w.writerows(data)
IP=[str(i)for i in range(1,41)]
ST=[f"{i}.{j}.{k}"for i,grp in enumerate([[8,5],[2,6,3,12],[5,1],[3,4,3,5,2],[4,3,5,2,3]],1)for j,n in enumerate(grp,1) for k in range(1,n+1)]
assert len(ST)==76
trans=Counter();sep=Counter();rank=Counter();labels0=Counter()
TR=[f'TR-{i:02}'for i in range(1,12)]
catalogs={'SF':ST,'TD':TR,'TRIM':list('ABCD'),'TC':IP,'PC':IP,'IP':IP,'KNOWN':IP,'IPK':IP}
def metric(d,K):
 n=sum(d.values());v=[x/n for x in d.values() if x]
 if not v:return ['']*6
 H=-sum(x*math.log2(x) for x in v)
 return [len(v),round(H,6),round(H/math.log2(K),6),round(2**H,5),round(100*max(v),5),round(100*sum(sorted(v,reverse=True)[:5]),5)]
raw=defaultdict(Counter);credit=defaultdict(Counter);reach=defaultdict(Counter);sources=defaultdict(set)
codes=defaultdict(Counter);freq=defaultdict(Counter);blanks=Counter();n=Counter();gcount=Counter();cl=Counter()
check=[['question','raw','unique','linked','excluded','unresolved','TC','PC','SF','missing_TC','missing_PC','missing_SF','TRIM','TD','TD_missing_method','KNOWN']]
sha={b:a for a,b in (r.split()for r in (BASE/'SHA256SUMS').read_text().splitlines() if r.strip())}
for arc in sorted(BASE.glob('Q-???.tar.xz')):
 q=arc.name[:5]
 if q=='Q-018':continue
 assert hashlib.sha256(arc.read_bytes()).hexdigest()==sha[arc.name]
 # Only the two required members are read, in memory.
 with tarfile.open(arc,'r|xz')as tf:
  d={Path(m.name).name:[json.loads(s) for s in tf.extractfile(m)if s.strip()] for m in tf if m.isfile() and Path(m.name).name in ('07_raw.jsonl','08_merge.jsonl')}
 assert len(d['08_merge.jsonl'])==1
 o=d['08_merge.jsonl'][0]['output'];u=o['unique_ideas'];A=d['07_raw.jsonl']
 ids=Counter(r['idea_id']for r in A)
 linked=Counter(i for y in u for i in y['merged_idea_ids'])
 ex=Counter(r['idea_id']for r in o['excluded_ideas']);un=Counter(r['idea_id']for r in o['unresolved_ideas'])
 assert set(ids.values())=={1} and ids==linked+ex+un
 loc=Counter();tags=defaultdict(list)
 for r in A:
  t={'TC':'TC','PC':'PC','SU_FIELD':'SF','TREND':'TD','TRIMMING':'TRIM','KNOWN':'KNOWN'}[r['source']]
  i=r['idea_id'];m=r.get('applied_method') or {};k=m.get('principle_code','');domain={'S':'eng','B':'biz'}[r['problem_id'][0]]
  valid=bool(k)
  if t=='TD':
   assert r['source_id'] in TR and (not k or k==r['source_id'])
   k=r['source_id'];assert '-TD-'+k+'-I' in i
   trans[q,domain,k,int(valid)]+=1
  if t=='PC':sep[q,domain,'+'.join(r['parameters']['separation'])]+=1
  if t in ('TC','PC','SF'):
   assert m['method_type']==('standard76' if t=='SF' else 'inventive_principle')
   if k and t=='SF':assert '-'+k+'-I' in i
   if k and t!='SF':assert r['inventive_principle'].split(',')[0]==k
  assert not k or k in catalogs[t]
  loc[t]+=1;loc['blank'+t]+=int(not valid)
  status='excluded'if i in ex else 'unresolved'if i in un else 'linked'
  for fam in ([t,'IP','IPK']if t in ('TC','PC') else [t,'IPK'] if t=='KNOWN' else [t]):
   for lane in [domain,'all']:
    for unit in [q,'ALL']:
     a=(unit,fam,lane);n[a]+=1
     if not k:blanks[a]+=1;continue
     raw[a][k]+=1
     sources[a].add((q,t,r['source_id'],k))
     if unit=='ALL':
      freq[a,k][status]+=1
      if valid:codes[a,k][m['principle_name']]+=1
     tags[i].append((a,k))
 for y in u:
  v=defaultdict(set)
  for i in y['merged_idea_ids']:
   for a,k in tags[i]:v[a].add(k)
  for a,w in v.items():
   gcount[a]+=1
   for k in sorted(w):credit[a][k]+=1/len(w);reach[a][k]+=1
 check.append([q,len(A),len(u),sum(linked.values()),len(ex),len(un)]+[loc[z]for z in ['TC','PC','SF','blankTC','blankPC','blankSF','TRIM','TD','blankTD','KNOWN']])
assert len(check)==21
total=['ALL']+[sum(x[i] for x in check[1:])for i in range(1,len(check[0]))];check.append(total);print(total)
assert total[1:3]==[43273,1644]
labels=['observed','H_bits','normalized','effective','top1_pct','top5_pct']
summary=[['question','family','domain','raw','empty','groups','basis','denominator',*labels]]
detail=[['family','domain','code','label_eng','label_biz','ideas','raw_pct','linked','excluded','unresolved','groups_reached','group_credit','group_pct','question_count','source_code_pairs','equal_question_pct']]
perq=[['question','family','domain','code','ideas','group_credit']]
for a in sorted(n):
 q,t,l=a;cat=catalogs[t]
 uniq=Counter(k[-1]for k in sources[a]);cr=credit[a]
 assert abs(sum(cr.values())-gcount[a])<1e-6
 for name,c in [('raw',raw[a]),('groups',cr),('source_code',uniq)]:
  summary.append([*a,n[a],blanks[a],gcount[a],name,round(sum(c.values())),*metric(c,len(cat))])
 if q!='ALL':
  for k in cat:
   if raw[a][k]:perq.append([*a,k,raw[a][k],round(credit[a][k],8)])
  continue
 qs=[d for d in raw if d[1:]==a[1:] and d[0]!='ALL' and sum(raw[d].values())]
 for k in cat:
  lab=[next(iter(codes[('ALL',t,h),k].most_common(1)),('',0))[0] for h in ('eng','biz')]
  c=raw[a][k];s=freq[a,k];p=sum(raw[d][k]/sum(raw[d].values())for d in qs)/len(qs)
  detail.append([t,l,k,*lab,c,round(100*c/sum(raw[a].values()),6),s['linked'],s['excluded'],s['unresolved'],reach[a][k],round(cr[k],8),round(100*cr[k]/gcount[a],6),sum(raw[d][k]>0 for d in qs),uniq[k],round(100*p,6)])
write('summary.csv',summary);write('numbers.csv',detail);write('question_codes.csv',perq);write('balance.csv',check)

write('trend_codes.csv',[['question','domain','source_id','has_method','ideas']]+[[q,d,t,m,v]for(q,d,t,m),v in sorted(trans.items())])
write('separation.csv',[['question','domain','set','ideas']]+[[*a,v]for a,v in sorted(sep.items())])
assert sum(sep.values())==15450 and sum(trans.values())==6491
