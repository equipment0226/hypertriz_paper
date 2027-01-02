"""python -B verification/depth_path_R5_1.py EVAL_REPO EXTRACTED_STAGES OUT; saved records only."""
from pathlib import Path
from collections import Counter
import sys,io,csv,json,re
from contextlib import redirect_stdout
with redirect_stdout(io.StringIO()):import endpoints_R5 as ep
folder=Path(sys.argv[2]);out=Path(sys.argv[3])
rows=[]
def calc(q,c,dd,maps,local,use,rep):
 plus={k for k in maps if '-IFR' in k}
 fresh={k:(maps[k] - maps.get(k.split('-IFR')[0],set()))&dd for k in plus if maps.get(k.split('-IFR')[0])}
 validsc={k:v&sc[k.split('-IFR')[0]]for k,v in fresh.items()}
 allbase=set().union(*(maps[k] for k in maps if k not in plus))
 freshq={k:s-allbase for k,s in fresh.items()}
 row=dict(q=q,arm=c,IFR=len(maps),extra=len(plus),N=len(rep))
 for tag,group in [('D2',{k:v&dd for k,v in maps.items()}),('extraD2',{k:maps[k]&dd for k in plus}),('delta',fresh),('same',validsc),('qscope',{k:v-allbase for k,v in validsc.items()}),('deltaQ',freshq),('IFRplus',{k:{1} for k in plus})]:
  match={r for r,k in local.items()if (k in plus if tag=='IFRplus' else use[r]&group.get(k,set()))}
  r0={k:v for k,v in rep.items() if v&match}
  row.update({tag+'_'+name:val for name,val in dict(IFR=sum(bool(x)for x in group.values()),used=len({local[r]for r in match}),raw=len(match),reach=len(r0),only=sum(v<=match for v in rep.values())).items()})
 rows.append(row)
for q in ep.qs:
 for c in 'ABCD':
  d=ep.dirs[q,c]
  inv,occ,sc=ep.build(q,c);dd={x for x,v in inv.items()if v[0]==2 and v[3]}
  raw=ep.raws[q,c]
  active={v['row']for v in raw.values()}
  maps={k:set()for k in active}
  for o,v in ep.orders(d,'문제 확장 분석'):
   s=v['scope_id'];ma={m['mapping_id']:set(m['resource_ids'])for m in v['resource_mappings']}
   for lp in v['local_problems']:
    i=re.search(r'-IFR([0-9]+)$',lp['local_problem_id'])
    key=s if lp['is_original_ifr'] else s+'-IFR'+(str(int(i[1])) if i else '?')
    if key in active:maps[key]=set().union(*(ma.get(m,set())for m in lp['mapping_ids']))
  # An absent base map provides no evidence of newness. Remove it when comparing.
  local={k:v['row']for k,v in raw.items()if v['track']!='알려진 해법 모으기'}
  use={k:ep.ids(raw[k])&sc[v.split('-IFR')[0]]for k,v in local.items()}
  rep={k:set(v['raw_refs'])for k,v in ep.info[q,c].items()}
  calc(q,c,dd,maps,local,use,rep)
for x in ep.rows(Path(__file__).parent/'stage/questions.csv'):
 q=x['q']
 if q=='Q-018':continue
 def get(k):return ep.lines(folder/q/(k+'.jsonl'))
 def both(k):return get(k+'_eng')+get(k+'_biz')
 res={r['resource_id']:r for dom in ['eng','biz']for v in ep.obj(folder/q/('04_catalog_'+dom+'.json')).values()for r in v}
 dd={k for k,v in res.items()if v['depth']==2 and (a:=res.get(v['parent_id']))and a['depth']==1 and (b:=res.get(a['parent_id']))and b['depth']==0}
 sc={v['scope_id']:set(v['candidate_resource_ids'])for v in both('04_scope')}
 maps={v['scope_id']:set().union(*(set(r['resource_ids'])for r in v['resource_mappings']))for v in both('06_local')}
 raw={r['idea_id']:r for r in get('07_raw')if r['source']!='KNOWN'}
 local={i:r['scope_id']for i,r in raw.items()}
 use={i:set(re.findall(r'(?<![A-Za-z0-9_-])ENV-[SB][0-9]+-R[0-9]+(?![A-Za-z0-9_-])',json.dumps(r.get('uses_resources',[]),ensure_ascii=False)))&sc[local[i].split('-IFR')[0]] for i,r in raw.items()}
 rep={n:set(v['merged_idea_ids']) for n,v in enumerate(get('08_merge')[0]['output']['unique_ideas'])}
 calc(q,'OP',dd,maps,local,use,rep)
 for key,src in [('D2_raw','raw_d2_strict'),('D2_reach','N_d2'),('extraD2_only','N_d2_extra_all'),('IFRplus_only','extra_only')]:assert rows[-1][key]==int(x[src])
for c in ['OP','A','B','C','D']:
 t=Counter()
 for r in rows:
  if r['arm']==c:t.update({k:v for k,v in r.items() if type(v)==int})
 print(c,{k:t[k]for k in t if k.startswith(('same','qscope'))})
out.mkdir(parents=True,exist_ok=True)
with (out/'depth_path.csv').open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

