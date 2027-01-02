"""Python 3.10+. Read only the 21 archived output folders. No model calls."""
from collections import Counter,defaultdict
from pathlib import Path
import sys,json,csv,math,re
root=Path(__file__).resolve().parent
dest=Path(sys.argv[1]) if len(sys.argv)>1 else root/'results'
dest.mkdir(exist_ok=True,parents=True)
def csvout(file,rows):
 fields=list(dict.fromkeys(k for r in rows for k in r))
 with open(dest/(file+'.csv'),'w',encoding='utf-8-sig',newline='')as f:
  w=csv.DictWriter(f,fields,restval=0);w.writeheader();w.writerows(rows)
summary=[];resource=[];local=[];parents=[];track=[];question=[];ifr=[];exceptions=[]
def work(folder):
 q=folder.name
 def get(name):
  return [json.loads(s) for s in (folder/(name+'.jsonl')).read_text().split('\n') if s.strip()]
 def group(st):return get(st+'_eng')+get(st+'_biz')
 def obj(n):return json.loads((folder/(n+'.json')).read_text())
 def base(k):return k.split('-IFR')[0]
 def level(k):return int(k.split('-IFR')[1]) if '-IFR'in k else 0
 def anomaly(k,v):exceptions.append(dict(q=q,kind=k,id=str(v)[:88]))
 meta=obj('sources')
 assert meta['question']==q and not meta['web'] and len(meta['stages'])==91
 p=get('01_redefine')[0]['output']['problems']
 problems=get('02_problems')
 sc=group('04_scope');exp=group('05_expand');loc=group('06_local')
 scopes={s['scope_id']:s for s in sc}
 ctx={s['scope_id']:s for s in loc}
 assert len(sc)==len(scopes) and len(ctx)==len(loc)
 pre=group('03_pre')
 sets=[t for a in pre for t in a.get('output',{}).get('problem_sets',[])]
 d=Counter(q=q,problem_groups=len(p),split=len(problems),eng=sum(t['output']['category']=='eng' for t in problems),pre=len(pre),pre_sets=len(sets),scope_count=len(sc),local_count=len(loc))
 d['biz']=d['split']-d['eng'];d['target_sets']=len(set(x['formulation_id']for x in sc));d['added_targets']=len(set(x['formulation_id']for x in sc if '-ALT' in x['formulation_id']))
 d['preIFR']=sum(len(x.get('output',{}).get('local_problems',[]))for x in exp)
 d['pre_d2']=sum(int(z['depth'])==2 for x in pre for z in x.get('output',{}).get('resource_catalog',[]))
 cats={**obj('04_catalog_eng'),**obj('04_catalog_biz')}
 res={v['resource_id']:v for cat in cats.values()for v in cat}
 assert len(res)==sum(map(len,cats.values()))
 def valid(k):
  x=res.get(k)
  if not x or x['depth']!=2:return False
  y=res.get(x['parent_id'])
  if not y or y['depth']!=1:return False
  w=res.get(y['parent_id'])
  return w is not None and w['depth']==0
 D2={k for k in res if valid(k)}
 for h in [0,1,2]:d['depth'+str(h)]=sum(x['depth']==h for x in res.values())
 d['valid_d2']=len(D2)
 sc2={k:set(x['candidate_resource_ids'])&D2 for k,x in scopes.items()}
 d['scope_d2']=sum(map(bool,sc2.values()))
 d['target_d2']=len({x['formulation_id']for k,x in scopes.items()if sc2[k]})
 d['distinct_scope_d2']=len(set().union(*sc2.values()))
 mapping={};local_stats={};stat_res=defaultdict(Counter)
 for k,s in scopes.items():
  for r in sc2[k]:stat_res[r]['scope']+=1
 for k,t in ctx.items():
  assert base(k)in scopes and (level(k)==0)==bool(t['is_original_ifr'])
  d['added']+=level(k)>0
  xx=[set(v['resource_ids']) for v in t['resource_mappings']]
  m=set().union(*xx)
  for z in m-set(res):anomaly('unresolved_mapping_resource',z)
  mapping[k]=m&D2
  selected=sc2[base(k)]&mapping[k]
  d['local_d2']+=bool(mapping[k]);d['local_d2_scope']+=bool(selected)
  d['added_d2']+=level(k)>0 and bool(mapping[k])
  d['d2_all_mappings']+=bool(xx)and all(v&D2 for v in xx)
  for r in mapping[k]:stat_res[r]['mapped']+=1
  local_stats[k]=Counter(q=q,scope=base(k),local_id=k,ifr=level(k),target=scopes[base(k)]['formulation_id'],mapping_count=len(xx),depth2_in_mapping=len(mapping[k]),also_in_scope=len(selected))
 d['d2_mapped']=len(set().union(*mapping.values()))
 d['d2_targets_mapped']=len({scopes[base(k)]['formulation_id'] for k in mapping if mapping[k]})
 before=get('07_raw')
 raw={x['idea_id']:x for x in before}
 assert len(raw)==len(before)==meta['counts']['original_ideas']
 d['raw']=len(raw)
 merge=get('08_merge')[0]['output']
 reps=get('09_representatives')
 d['N']=len(reps);d['after_group']=merge['merge_summary']['after_group']
 assert d['N']==len(merge['unique_ideas'])==len(set(x['unique_id']for x in reps))
 d['excluded']=len(merge['excluded_ideas']);d['unresolved']=len(merge['unresolved_ideas'])
 represented=set()
 tracks=defaultdict(Counter);lv=defaultdict(Counter);tags={};used={};origin={}
 origin_bins={}
 for k,v in raw.items():
  j=v['scope_id'];tech=v['source'];t=tracks[tech];t['raw']+=1
  if j not in ctx:anomaly('unknown_local',j)
  known=tech=='KNOWN'
  b=-1 if known else level(j);origin[k]=b
  lv[b]['raw']+=1
  if b>=0 and j in ctx:local_stats[j]['raw']+=1
  if b>0:d['raw_extra']+=1
  rr=set(re.findall(r'(?<![A-Za-z0-9_-])ENV-[SB][0-9]+-R[0-9]+(?![A-Za-z0-9_-])',json.dumps(v.get('uses_resources',[]),ensure_ascii=False)))
  d['raw_with_ids']+=bool(rr)
  for z in rr-set(res):anomaly('unknown_raw_resource',z)
  d['raw_d2_any']+=bool(rr&D2)
  zz=(rr&mapping.get(j,set())) if not known else set()
  strict=zz&sc2.get(base(j),set());tags[k]=bool(strict);used[k]=strict
  d['raw_d2_map']+=bool(zz);d['raw_d2_strict']+=bool(strict)
  if strict:
   if b>0:d['raw_d2_extra']+=1
   local_stats[j]['raw_d2']+=1;lv[b]['depth2_raw']+=1
   for r in strict:stat_res[r]['raw']+=1
 ret_ids=set()
 for i,(m,v)in enumerate(zip(merge['unique_ideas'],reps),1):
  assert v['merge_position']==i
  ids=m['merged_idea_ids'];S=set(ids)
  assert S and len(S)==len(ids)==v['source_idea_count'] and not S&represented and S<=raw.keys()
  represented |= S
  tid=v['unique_id'];srcs={raw[k]['source']for k in S}
  lev=set(origin[k]for k in S)
  ex={b for b in lev if b>0};orig=0 in lev;known=-1 in lev
  label='extra_only'if ex and min(lev)>0 else 'mixed' if ex else 'known_only' if lev=={-1}else 'original_and_known'if known else 'original_only'
  d[label]+=1; d['any_extra']+=bool(ex);d['multi_track']+=len(srcs)>1
  d['label_extra']+='-IFR'in tid
  d['label_extra_mixed']+='-IFR'in tid and label=='mixed'
  d['label_original_hidden']+='-IFR'not in tid and bool(ex)
  d['multiple_scopes']+=len({base(raw[k]['scope_id'])for k in S})>1
  all2=set().union(*(used[k] for k in S));ret_ids|=all2
  d['N_d2']+=bool(all2);d['N_d2_all']+=all(tags[k]for k in S)
  d['N_d2_extra']+=any(tags[k] and origin[k]>0 for k in S)
  d['N_d2_extra_all']+=all(tags[k] and origin[k]>0 for k in S)
  d['N_d2_explicit']+=any(res[r]['basis']=='explicit' for r in all2)
  for r in all2:stat_res[r]['N']+=1
  for sid in set(raw[k]['scope_id'] for k in S if origin[k]>=0):
   if sid in local_stats:local_stats[sid]['N']+=1
  for sid in set(raw[k]['scope_id']for k in S if tags[k]):
   local_stats[sid]['N_d2']+=1
  for t in srcs:tracks[t]['N_any']+=1;tracks[t]['N_only']+=len(srcs)==1;tracks[t]['share']+=1/len(srcs)
  for b in lev:lv[b]['N_any']+=1;lv[b]['N_only']+=len(lev)==1;lv[b]['share']+=1/len(lev)
  parents.append(dict(q=q,representative=tid,origins=label,depth2_strict=len(all2),support=len(S),depth2_raw=sum(tags[z]for z in S),depth2_added_raw=sum(tags[z]and origin[z]>0 for z in S),tracks=' '.join(sorted(srcs)),IFRs=' '.join(map(str,sorted(lev))),source_ids=' '.join(ids)))
 assert abs(sum(t['share'] for t in tracks.values())-d['N'])<1e-7
 dropped=[x['idea_id']for x in merge['excluded_ideas']+merge['unresolved_ideas']]
 assert len(dropped)+len(represented)==len(raw) and set(dropped)|represented==set(raw)
 d['d2_contributing']=len(ret_ids)
 d['distinct_raw_d2']=sum(z['raw']>0 for z in stat_res.values())
 d['local_raw_d2']=sum(z['raw_d2']>0 for z in local_stats.values());d['local_retained_d2']=sum(z['N_d2']>0 for z in local_stats.values())
 d['scope_retained_d2']=len({base(k)for k,z in local_stats.items()if z['N_d2']>0})
 d['targets_retained_d2']=len({scopes[base(k)]['formulation_id']for k,z in local_stats.items()if z['N_d2']>0})
 d['added_targets_retained_d2']=len({scopes[base(k)]['formulation_id']for k,z in local_stats.items()if z['N_d2']>0 and '-ALT' in scopes[base(k)]['formulation_id']})
 d['local_extra_retained_d2']=sum(z['N_d2']>0 and level(k)>0 for k,z in local_stats.items())
 d['scopes_seen']=len({base(k)for k,z in local_stats.items() if z['N']>0});d['local_seen']=sum(z['N']>0 for z in local_stats.values())
 for k,z in local_stats.items():
  t=lv[level(k)];t['local']+=1;t['local_contributing']+=z['N']>0;t['mapped']+=bool(mapping[k]);t['d2_contributing']+=z['N_d2']>0
 def H(ps):return -sum(x*math.log2(x)for x in ps if x>0)
 d['entropy_bits']=H(t['raw']/len(raw)for t in tracks.values())
 d['H_norm']=d['entropy_bits']/math.log2(6);d['effective']=2**d['entropy_bits'];d['H_share']=H(t['share']/d['N']for t in tracks.values())
 for t,x in sorted(tracks.items()):track.append(dict(q=q,track=t,**x))
 for t,x in sorted(lv.items()):ifr.append(dict(q=q,level=t,**x))
 for t in D2:resource.append(dict(q=q,resource_id=t,basis=res[t]['basis'],**stat_res[t]))
 local.extend(local_stats.values());summary.append(d)
if __name__=='__main__':
 for folder in sorted(root.glob('Q-???')):
  work(folder)
 for key,v in [('questions',summary),('resources',sorted(resource,key=lambda x:(x['q'],x['resource_id']))),('locals',local),('representatives',parents),('tracks',track),('ifr',ifr),('exceptions',exceptions)]:
  csvout(key,v)
 print(len(summary),len(local),len(parents),len(exceptions))
