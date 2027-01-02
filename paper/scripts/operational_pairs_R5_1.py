"""Usage: python -B verification/operational_pairs_R5_1.py EXTRACTED_RAILWAY_FOLDER [csv_output_directory]"""
import csv,sys,re,json,itertools
from pathlib import Path
from collections import Counter,defaultdict
root=Path(sys.argv[1])
qs=[x['q'] for x in csv.DictReader((Path(__file__).parent/'stage/questions.csv').open(encoding='utf-8-sig'))]
reports=[];examples=[]
for q in qs:
    f=root/q
    def get(k):return [json.loads(s)for s in (f/(k+'.jsonl')).open()if s.strip()]
    def combined(k):return get(k+'_eng')+get(k+'_biz')
    res={r['resource_id']:r for field in ('eng','biz') for cat in json.load((f/('04_catalog_'+field+'.json')).open()).values()for r in cat}
    def parent(x):
        if x not in res:return None
        d=res[x]['depth']
        while d>0:
            x=res[x]['parent_id'];d-=1
            if x not in res or res[x]['depth']!=d:return None
        return x
    def pairs(ids):
        return set(itertools.combinations(sorted(set(ids)),2))
    def relevant(pair):
        a,b=pair
        return parent(a) and parent(b) and parent(a)!=parent(b) and sorted([res[a]['depth'],res[b]['depth']]) in ([1,2],[2,2])
    scopes={s['scope_id']:set(s['candidate_resource_ids'])for s in combined('04_scope')}
    dp={s:{p for p in pairs(v)if relevant(p)} for s,v in scopes.items()}
    local=combined('06_local')
    ids={l['scope_id']:l['scope_id'].split('-IFR')[0] for l in local}
    mapped={l['scope_id']:set().union(*(pairs(m['resource_ids'])for m in l['resource_mappings']))&dp[ids[l['scope_id']]]for l in local}
    tags=set();tag_extra=set();links=set();d2_ids={};raw=0
    for v in get('07_raw'):
        if v['source']=='KNOWN':continue
        k=v['scope_id']
        got=set(re.findall(r'(?<![A-Za-z0-9_-])ENV-[SB][0-9]+-R[0-9]+(?![A-Za-z0-9_-])',json.dumps(v.get('uses_resources',[]),ensure_ascii=False)))
        matches=pairs(got)&mapped[k]
        if matches:
            tags.add(v['idea_id'])
            if '-IFR' in k:tag_extra.add(v['idea_id'])
            links.update((ids[k],p) for p in matches)
            d2_ids[v['idea_id']]=sorted(matches)[0]
    reps=get('09_representatives')
    units=get('08_merge')[0]['output']['unique_ideas'];assert len(reps)==len(units)
    def count(e):return sum(bool(e.intersection(k['merged_idea_ids']))for k in units)
    def solely(e):return sum(bool(k['merged_idea_ids'])and set(k['merged_idea_ids'])<=e for k in units)
    # A link example per case, without private text or internal prompts.
    for v,b in zip(reps,units):
        hits=sorted(tag_extra.intersection(b['merged_idea_ids']))
        if hits:
            u=hits[0];examples.append([q,u,*d2_ids[u],v['unique_id']]);break
    reports.append(dict(q=q,scopes=len(scopes),local=len(local),candidate=sum(map(len,dp.values())),
       map_pair=len({(ids[l],p)for l,v in mapped.items()for p in v}),raw_pair=len(links),raw=len(tags),raw_extra=len(tag_extra),N=len(reps),
       N_pair=count(tags),N_all=solely(tags),N_pair_extra=count(tag_extra),N_extra_all=solely(tag_extra)))
s=Counter()
for r in reports:
    if r['q']!='Q-018':s.update({a:b for a,b in r.items()if a!='q'})
assert s['N']==1644
print(json.dumps({'regular':s,'by_question':reports},ensure_ascii=False,indent=2))
if len(sys.argv)>2:
    dest=Path(sys.argv[2]);dest.mkdir(parents=True,exist_ok=True)
    with (dest/'regular_pairs.csv').open('w',encoding='utf-8-sig',newline='')as f:
        w=csv.DictWriter(f,fieldnames=list(reports[0]));w.writeheader();w.writerows(reports)
    with (dest/'examples.csv').open('w',encoding='utf-8-sig',newline='')as f:
        w=csv.writer(f);w.writerow(['q','raw','first','second','rep']);w.writerows(examples)
