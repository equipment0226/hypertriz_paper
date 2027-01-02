"""Post hoc source accounting, no generation. python -B verification/origins_R5_1.py EXTRACTED_STAGES OUT [EVALSET_XLSX].
The single AI coding of D/E/F is an INPUT to this calculation, not a replayed
human assessment. Codes O=stated concept, X=extra concept, ?=mixed/unclear.
A saved representative is never split, rematched or regenerated.
"""
from collections import Counter,defaultdict
from pathlib import Path
import sys,re,json,csv,hashlib
here=Path(__file__).resolve().parent
d=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(exist_ok=True,parents=True)
def read(p):return list(csv.DictReader(p.open(encoding='utf-8-sig')))
def write(name,z):
 with (out/(name+'.csv')).open('w',encoding='utf-8-sig',newline='')as f:
  w=csv.DictWriter(f,fieldnames=z[0].keys());w.writeheader();w.writerows(z)
def get(k):return [json.loads(t) for t in (d/q/(k+'.jsonl')).open()if t.strip()]
def allrows(k):return get(k+'_eng')+get(k+'_biz')
review=defaultdict(dict)
for r in read(here/'funnel/resource_review.csv'):
 assert r['id'] not in review[r['q']]
 review[r['q']][r['id']]=r
assert len(review)==20 and sum(map(len,review.values()))==2458
existing={r['q']:r for r in read(here/'stage/questions.csv')}
reps0={(v['q'],v['representative']):v for v in read(here/'stage/representatives.csv')}
if len(sys.argv)>3:
 import openpyxl
 wb=openpyxl.load_workbook(sys.argv[3],read_only=True,data_only=True)
 questions={r[0].replace('Q','Q-'):r[3:6]for r in list(wb.worksheets[0].values)[1:]if r[0]}
 hashes=[dict(q=k,sha256=hashlib.sha256(json.dumps(questions[k],ensure_ascii=False).encode()).hexdigest()) for k in review]
 write('input_hashes',hashes)
 if (here/'funnel/input_hashes.csv').exists() and (out/'input_hashes.csv').resolve()!=(here/'funnel/input_hashes.csv').resolve():assert hashes==read(here/'funnel/input_hashes.csv')
def cat(keys,code):
 if any(code.get(k)=='X'for k in keys):return 'X'
 if keys and all(code.get(k)=='O'for k in keys):return 'O'
 return 'U'
def fmt(s):return ' '.join(sorted(s))
def uv(v):return set(re.findall(r'(?<![A-Za-z0-9_-])ENV-[SB][0-9]+-R[0-9]+(?![A-Za-z0-9_-])',json.dumps(v.get('uses_resources',[]),ensure_ascii=False)))
def typeN(tags):
 if tags=={'O'}:return 'O'
 if tags=={'X'}:return 'X'
 if 'O'in tags and 'X'in tags:return 'M'
 if tags=={'K'}:return 'K'
 return 'U'
detail=[];replist=[];loclist=[];summary=[];robust=[];table=[];extra=[];sums=defaultdict(Counter)
for q,rv in sorted(review.items()):
 res={r['resource_id']:r for dom in ['eng','biz']for v in json.load((d/q/('04_catalog_'+dom+'.json')).open()).values()for r in v}
 assert set(rv)==set(res) and all((v['name'],v['basis'],v['depth'])==(rv[k]['name'],rv[k]['logged_basis'],int(rv[k]['depth'])) for k,v in res.items())
 code0={k:v['input_review'] for k,v in rv.items()}
 def valid(k):
  if k not in res:return False
  x=res[k]
  while x['depth']:
   y=res.get(x['parent_id'])
   if not y or y['depth']!=x['depth']-1:return False
   x=y
  return True
 scopes={r['scope_id']:r for r in allrows('04_scope')}
 active={k:set(v['candidate_resource_ids'])for k,v in scopes.items()}
 local={r['scope_id']:r for r in allrows('06_local')}
 base={k:k.split('-IFR')[0]for k in local}
 added={k:not v['is_original_ifr']for k,v in local.items()}
 maps={k:set().union(*(set(m['resource_ids'])for m in v['resource_mappings'])) for k,v in local.items()}
 assert all(added[k]==(k!=base[k])for k in local)
 raw={v['idea_id']:v for v in get('07_raw')}
 known={k for k,v in raw.items()if v['source']=='KNOWN'}
 loc={k:v['scope_id']for k,v in raw.items()if k not in known}
 uses={k:uv(raw[k])for k in raw}
 same={k:uses[k]&maps[s]&active[base[s]] for k,s in loc.items()}
 d2={k for k in rv if res[k]['depth']==2 and valid(k)}
 d2ids={k for k,v in same.items()if v&d2}
 groups={};parent={}
 for i,(v,x) in enumerate(zip(get('09_representatives'),get('08_merge')[0]['output']['unique_ideas']),1):
  rep=v['unique_id'];ids=set(x['merged_idea_ids'])
  assert i==v['merge_position'] and ids==set(reps0[q,rep]['source_ids'].split()) and len(ids)==v['source_idea_count']
  assert ids and not ids.intersection(parent) and ids<=raw.keys()
  groups[rep]=ids
  parent.update({k:rep for k in ids})
 def links(tag):
  return {parent[k] for k in tag if k in parent}
 def only(tag):return {i for i,v in groups.items()if v<=tag}
 def path(k):
  return 'K' if k in known else 'I' if added[loc[k]] else 'B'
 IR={k for k in loc if path(k)=='I'}
 assert (len(raw),len(d2ids),len(links(d2ids)),len(IR),len(only(IR)),len(groups))==tuple(int(existing[q][k]) for k in ('raw','raw_d2_strict','N_d2','raw_extra','extra_only','N'))
 for mode,code in [('read',code0),('wide',{k:'O' if c=='?' else c for k,c in code0.items()}),('narrow',{k:'X' if c=='?' else c for k,c in code0.items()}),('logged',{k:'O' if v['basis']=='explicit' else 'X'for k,v in res.items()}),('depth',{k:'O' if v['depth']<2 else 'X' for k,v in res.items()}),('root',{k:'O' if v['depth']==0 else 'X' for k,v in res.items()})]:
  X={k for k,x in code.items() if x=='X'}
  lab={s:cat(m,code) for s,m in maps.items()}
  # direct citation, plus a stricter three-way intersection check
  rawlab={k:'K' if k in known else cat(uses[k],code)for k in raw}
  strict={k:'K' if k in known else 'X' if same[k]&X else 'O' if rawlab[k]=='O' and same[k] else 'U'for k in raw}
  samex={k for k,t in strict.items()if t=='X'}
  first={k for k in IR if (same[k]&X)-maps[base[loc[k]]]}
  newscope={s for s in local if added[s] and (maps[s]&X&active[base[s]])-maps[base[s]]}
  originals={k for k in loc if path(k)=='B' and rawlab[k]=='O'}
  first0=set(first);scope0=set(newscope)
  first={k for k in first if maps[base[loc[k]]]}
  newscope={s for s in newscope if maps[base[s]]}
  allbase=set().union(*(maps[s] for s in local if not added[s]))
  globalfirst={k for k in first if (same[k]&X)-allbase}
  globalnew={s for s in newscope if (maps[s]&X&active[base[s]])-allbase}
  basejoint={k for k in originals if lab[loc[k]]=='O' and same[k]}
  joint={k for k in loc if lab[loc[k]]=='O' and rawlab[k]=='O' and same[k]}
  assert first<=IR and first<=samex
  Nlab={rep:typeN({rawlab[i]for i in ids}) for rep,ids in groups.items()}
  if mode=='read':
   for k,v in raw.items():
    s=loc.get(k,'')
    detail.append(dict(q=q,raw_id=k,source=v['source'],local=s,route=path(k),ids=fmt(uses[k]),class_raw=rawlab[k],linked_ids=fmt(same.get(k,set())&X),d2_link=int(k in d2ids),new_q=int(k in globalfirst),base_joint=int(k in basejoint),additional_id=fmt((same[k]&X)-maps[base[s ]])if k in first else '',N=parent.get(k,'')))
   for s in local:
    loclist.append(dict(q=q,local=s,target=scopes[base[s]]['formulation_id'],route='I'if added[s]else 'B',mapped=fmt(maps[s]),resource_class=lab[s],added_in_scope=fmt((maps[s]&X&active[base[s]])-maps[base[s]]) if s in newscope else "",d2=int(bool(maps[s]&d2&active[base[s]]))))
   for rep,ids in groups.items():
    t=Counter(rawlab[k]for k in ids)
    z=Counter(path(k)for k in ids)
    replist.append(dict(q=q,rep=rep,N_class=Nlab[rep],question_new=len(ids&globalfirst),strict_base=len(ids&basejoint),n=len(ids),**{k:t[k]for k in 'OXUK'},IFR0=z['B'],IFRplus=z['I'],basic=len(ids&originals),new_link=len(ids&first),IFRplus_d2=len(ids&IR&d2ids),linkedX=len(ids&samex)))
  stats=Counter(resources=len(rv),IFR=len(local),raw=len(raw),N=len(groups))
  for prefix,vals,levels in [('res',code,'OX?'),('l',lab,'OXU'),('B',{s:lab[s]for s in lab if not added[s]},'OXU'),('I',{s:lab[s]for s in lab if added[s]},'OXU'),('r',rawlab,'OXUK'),('b',{k:rawlab[k]for k in loc if path(k)=='B'},'OXU'),('i',{k:rawlab[k]for k in IR},'OXU'),('s',strict,'OXUK'),('N',Nlab,'OXMUK')]:
   t=Counter(vals.values())
   for c in levels:stats[prefix+'_'+c]=t[c]
   assert sum(t[c]for c in levels)==len(vals)
  stats.update(dict(looseIFR=len(scope0),looseIFRused=len({loc[k]for k in first0}),gIFR=len(globalnew),gIFRused=len({loc[k]for k in globalfirst}),gIFRret=len({loc[k]for k in globalfirst if k in parent}),newIFR=len(newscope),newIFRused=len({loc[k]for k in first}),newIFRret=len({loc[k]for k in first if k in parent}),nox=len({s for s in local if not maps[s]})))
  for name,ids in [('O',{k for k,t in rawlab.items()if t=='O'}),('X',{k for k,t in rawlab.items()if t=='X'}),('Xcheck',samex),('I',IR),('D',d2ids),('DI',d2ids&IR),('IX',IR&samex),('new',first),('loose',first0),('qnew',globalfirst),('joint',joint),('basejoint',basejoint),('base',originals),('known',known),('baseKnown',originals|known),('ext',IR|samex),('extD',IR|d2ids)]:
   stats[name+'_raw']=len(ids);stats[name+'_reach']=len(links(ids));stats[name+'_only']=len(only(ids))
  for name,ids in [('base',originals),('BX',originals|known),('IFR0',raw.keys()-IR),('simple',set(raw)-IR-d2ids)]:
   stats[name+'_uncovered']=len(groups)-len(links(ids))
  stats['unlinked']=len(raw)-len(parent)
  stats['base_and_ext']=len(links(originals)&links(IR|samex))
  stats['XnewBase']=len(only(samex|IR)-only(IR))
  assert stats['N']==sum(stats['N_'+k]for k in 'OXMUK')
  sums[mode].update(stats);robust.append(dict(q=q,mode=mode,**stats))
  if mode=='read':summary.append(dict(q=q,**stats))
write('source_counts',summary);write('source_sensitivity',robust)
write('source_raw',detail);write('source_reps',replist);write('source_local',loclist)
write('source_totals',[dict(mode=k,**v) for k,v in sums.items()])
print(json.dumps(sums['read'],ensure_ascii=False,indent=1))

