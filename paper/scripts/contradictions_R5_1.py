"""python -B verification/contradictions_R5_1.py EXTRACTED_STAGES OUT.
Static deletion audit only. No generations. Exclude Q-018. Count TC/PC issue
statements at the local input, requiring exact issue strings for raw links.
"""
import csv,json,re,sys
from pathlib import Path
from collections import Counter,defaultdict
folder=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
def read(f):return list(csv.DictReader((Path(__file__).parent/f).open(encoding='utf-8-sig')))
def save(k,records):
 with (out/(k+'.csv')).open('w',encoding='utf-8-sig',newline='')as f:
  w=csv.DictWriter(f,fieldnames=list(records[0]));w.writeheader();w.writerows(records)
def load(k):return [json.loads(t) for t in (folder/q/(k+'.jsonl')).open() if t.strip()]
def both(k):return load(k+'_eng')+load(k+'_biz')
def ids(v):return set(re.findall(r'(?<![A-Za-z0-9_-])ENV-[SB][0-9]+-R[0-9]+(?![A-Za-z0-9_-])',json.dumps(v.get('uses_resources',[]),ensure_ascii=False)))
def ms(v):return set(re.findall(r'(?<![A-Za-z0-9_-])[BS]\d+(?:-IFR\d+)?-M\d+(?![A-Za-z0-9_-])',v))
def tos(v):return ' '.join(sorted(v))
detail=[];records=[];merged=[];tot=Counter();bridge=[]
for x in read('stage/questions.csv'):
 q=x['q']
 if q=='Q-018':continue
 res={r['resource_id']:r for dom in ['eng','biz']for v in json.load((folder/q/('04_catalog_'+dom+'.json')).open()).values()for r in v}
 dd={k for k,v in res.items()if v['depth']==2 and (a:=res.get(v['parent_id']))and a['depth']==1 and (b:=res.get(a['parent_id']))and b['depth']==0}
 sc={v['scope_id']:set(v['candidate_resource_ids'])for v in both('04_scope')}
 local={v['scope_id']:v for v in both('06_local')}
 allrows={s:{m['mapping_id']:set(m['resource_ids'])for m in v['resource_mappings']}for s,v in local.items()}
 base=lambda s:s.split('-IFR')[0]
 def drow(s,v):return v&dd&sc[base(s)]
 rem={s:{k:drow(s,v)for k,v in m.items()}for s,m in allrows.items()}
 before=Counter()
 for z in both('05_expand'):
  v=z['output'];s=v['scope_id'];m=v['resource_mappings'];before['maps']+=len(m)
  before['scope_unresolved']+=int(s not in sc)*len(m)
  if s in sc:before['mapsD']+=sum(bool(drow(s,set(a['resource_ids'])))for a in m)
  before['mapsAnyD']+=sum(bool(set(a['resource_ids'])&dd)for a in m)
 t=Counter(scope_unresolved=before['scope_unresolved'],maps=before['maps'],mapsD=before['mapsD'],mapsAnyD=before['mapsAnyD'])
 for name,ss in [('L',local),('I',[s for s in local if '-IFR' in s])]:
  t[name]=len(ss)
  t[name+'any']=sum(any(rem[s].values()) for s in ss)
  t[name+'all']=sum(bool(rem[s]) and all(rem[s].values())for s in ss)
  t[name+'zero']=sum(not rem[s]for s in ss)
  t[name+'solo']=sum(len(rem[s])==1 and any(rem[s].values()) for s in ss)
  t[name+'allAny']=sum(bool(allrows[s]) and all(v&dd for v in allrows[s].values())for s in ss)
 raw={r['idea_id']:r for r in load('07_raw')}
 rep={v['unique_id']:set(z['merged_idea_ids'])for v,z in zip(load('09_representatives'),load('08_merge')[0]['output']['unique_ideas'])}
 lookup={k:i for i,v in rep.items()for k in v}
 t['N']=len(rep);t['raw']=len(raw)
 rr=defaultdict(list)
 for k,v in raw.items():
  if v['source']in ['TC','PC']:rr[v['scope_id'],v['source'],v['issue']].append(k)
 hits=defaultdict(set);rawA=set();rawD=set();rawJ=set()
 for s,v in local.items():
  for tag,field,issue in [('TC','trade_offs','trade_off_issue'),('PC','paradoxs','paradox_issue')]:
   for j,item in enumerate(v[field],1):
    u=item[issue];m=ms(u); good=m&allrows[s].keys()
    d=set().union(*(rem[s][k]for k in good));flag=bool(m)and m==good and all(rem[s][k]for k in good)
    linked=set(rr.get((s,tag,u),[]))
    cites={k for k in linked if ids(raw[k])&d}
    for mode,inc in [(tag,True),(tag+'I','-IFR'in s)]:
     if not inc:continue
     for key,w in [('',1),('matched',bool(good)),('any',bool(d)),('all',flag),('used',bool(cites)),('usedAll',bool(cites)and flag)]:
      t[mode+key]+=int(w)
    for k in linked:rawA.add(k)
    if d:rawD.update(linked)
    if flag:rawJ.update(linked)
    hits[tag].update(cites)
    if flag:hits['all'].update(cites)
    if '-IFR' in s:hits['extra'].update(cites)
    if '-IFR'in s and flag:hits['extra_all'].update(cites)
    if '-IFR'in s and allrows[base(s)]:
     fresh=d-set().union(*allrows[base(s)].values())
     new={k for k in cites if ids(raw[k])&fresh}
     hits['fresh'].update(new)
    else:new=set()
    detail.append(dict(q=q,local=s,track=tag,index=j,relation=tos(good),d2=tos(d),all_d2=int(flag),raw=len(linked),cited=len(cites),new=len(new),N=tos({lookup[k]for k in cites if k in lookup})))
    for k in sorted(cites):bridge.append(dict(q=q,local=s,track=tag,index=j,raw=k,d2=tos(ids(raw[k])&d),new=int(k in new),rep=lookup.get(k,'')))
 hits['chain']=hits['TC']|hits['PC']
 hits['any']=rawD;hits['allmap']=rawJ;hits['match']=rawA
 hits['alltcpc']={k for k,v in raw.items()if v['source']in ['TC','PC']}
 hits['extrasc']={k for k,v in raw.items()if v['source']!='KNOWN'and '-IFR'in v['scope_id']and rem[v['scope_id']]and all(rem[v['scope_id']].values())}
 hits['extrascD']={k for k in hits['extrasc'] if set().union(*rem[raw[k]['scope_id']].values()) & ids(raw[k])}
 for kind in ['alltcpc','match','any','allmap','TC','PC','chain','all','extra','extra_all','fresh','extrasc','extrascD']:
  z=hits[kind]
  t[kind+'_raw']=len(z);t[kind+'_N']=len({lookup[k]for k in z if k in lookup});t[kind+'_only']=sum(zz<=z for zz in rep.values())
 t['IFRfreshTCPC']=len({raw[k]['scope_id']for k in hits['fresh']})
 for name,z in rep.items():
  merged.append(dict(q=q,N=name,raw=len(z),TC=len(z&hits['TC']),PC=len(z&hits['PC']),extra=len(z&hits['extra']),new=len(z&hits['fresh']),all_map=len(z&hits['all'])))
 records.append(dict(q=q,**t));tot.update(t)
print(json.dumps(tot))
save('tcpc_summary',records);save('tcpc_issues',detail);save('tcpc_links',bridge);save('tcpc_N',merged)

