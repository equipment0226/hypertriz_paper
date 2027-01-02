"""Saved evidence only. python -B verification/funnel_R5_1.py ROOT
Optional 2nd argument is an empty output directory for tables (contains no free text).
The restored labels used for D2 are defined in endpoints_R5.py. Candidate-pair
counts are co-listings, not validated interactions or assumed independent trials.
"""
from collections import Counter,defaultdict
from itertools import combinations
from statistics import mean,median
from contextlib import redirect_stdout
import sys,io,math,csv,json,re,pathlib
with redirect_stdout(io.StringIO()):
 import endpoints_R5 as ep
if not __debug__:raise RuntimeError('Keep assertions enabled.')
out=[]; scrows=[];trace=[];trials={}
def pairs(s):return set(combinations(sorted(s),2))
for q in ep.qs:
 for c in ('A','B','C','D','A_r2'):
    if (q,c) not in ep.dirs:continue
    d=ep.dirs[q,c];s=ep.obj(d/'summary.json');z=s['expansion'];m=s['merging']
    assert ep.obj(d/'run.json')['depth_profile']=='standard'
    inv,occ,sc=ep.build(q,c);raw=ep.raws[q,c]; reps=ep.info[q,c]
    assert len(sc)==s['scopes']['total'] and len(raw)==s['raw_ideas']['total']
    assert sum(s['raw_ideas']['by_stage'].values())==len(raw)
    byraw=defaultdict(set)
    for k,row in reps.items():
        for a in row['raw_refs']:byraw[a].add(k)
    def root(a):
        if a not in inv or not inv[a][3]:return None
        while inv[a][2]:a=inv[a][2]
        return a
    def target(pair):
        x,y=pair
        return bool(root(x) and root(y) and root(x)!=root(y) and sorted([inv[x][0],inv[y][0]]) in ([1,2],[2,2]))
    count=Counter()
    dispatches=[z['order_id'].split('~')[0] for z in ep.rows(d/'orders.csv') if z['stage']=='기능 분석']
    assert len(set(dispatches))==len(dispatches)
    dispatched=set(dispatches)
    assert {y['row']for y in raw.values()}==dispatched
    linked=set();linked_extra=set();mapped_refs=set()
    orders=ep.orders(d,'문제 확장 분석')
    for o,v in orders:
        u=v['scope_id'];resources=sc[u];eligible=pairs(resources)
        maps={r['mapping_id']:set(r['resource_ids'])for r in v['resource_mappings']}
        assert len(maps)==len(v['resource_mappings'])
        mapped=set().union(*(pairs(vv)for vv in maps.values()))
        mt=set().union(*maps.values())
        both=mapped&eligible
        dpaired={a for a in eligible if target(a)}
        here={k for k in dispatched if k.split('-IFR')[0]==u}
        cited=set();back=set();back_extra=set();used=set()
        for lp in v['local_problems']:
            # Join on scope id and the IFR index, never a text-similarity match.
            # A non-numbered extra in Q006/A has no matching downstream job.
            i=re.search(r'-IFR([0-9]+)$',lp['local_problem_id'])
            key=u if lp['is_original_ifr'] else u+'-IFR'+(str(int(i[1])) if i else '?')
            if key not in here:
                assert (q,c,u,lp['local_problem_id'])==('Q-006','A','S5','S5-IFR-control-on-off')
                continue
            assert key not in mapped_refs
            mapped_refs.add(key)
            mm=set(lp['mapping_ids']);used.update(mm)
            valid=set().union(*(pairs(maps.get(k,set()))for k in mm))
            cited.update(valid)
            for ref,item in raw.items():
                if item['row']!=key or item['track']=='알려진 해법 모으기':continue
                seen=valid&pairs(ep.ids(item))&eligible
                if not seen:continue
                back.update(seen)
                if '-IFR' in key:back_extra.update(seen)
                for pair in sorted(seen&dpaired):
                    trace.append([q,c,u,key,*pair,ref,','.join(sorted(byraw[ref]))])
                if seen&dpaired:
                    linked.update(byraw[ref])
                    if '-IFR' in key:linked_extra.update(byraw[ref])
        vals=dict(pool=len(resources),possible=len(eligible),mapped_pairs=len(mapped),same_pairs=len(both),
           cited_pairs=len(cited&eligible),pair_raw=len(back),deep_pair=len(dpaired),deep_mapped=len(dpaired&both),deep_back=len(dpaired&back),deep_extra=len(dpaired&back_extra),
           maps=len(maps),maps_used=len(used & maps.keys()),scope_refs=len(mt&resources),ids_in_maps=len(mt),
           local=len(v['local_problems']),dispatched=len(here),two_out=int(len(here)==2))
        count.update(vals);scrows.append(dict(q=q,arm=c,scope=u,**vals))
    assert count['maps']==z['resource_mappings'] and count['local']==z['local_problems']
    assert dispatched-mapped_refs==({('Q-007','A'):{'S1'},('Q-007','B'):{'S1'},('Q-001','A_r2'):{'S5'}}.get((q,c),set()))
    assert count['dispatched']==len(dispatched)
    st=s['raw_ideas']['by_stage']
    n=sum(1 for v in reps.values() if v['mentioned_in_review'])
    members=[len(v['raw_refs'])for v in reps.values()]
    assert len(members)==int(ep.runs[q,c]['solutions'])
    raw_extra=sum('-IFR'in r['row']and r['track']!='알려진 해법 모으기' for r in raw.values())
    mixed=sum(r['origin']=='both'for r in reps.values())
    extra_only=sum(r['origin']=='added'for r in reps.values())
    prob=s['problems']['resource_analyses']
    r=dict(q=q,arm=c,problems=prob,resources=s['resources']['total'],d2=s['resources']['depth_2'],scopes=len(sc),analysed=len(orders),
       **count,deep_reps=len(linked),deep_add_reps=len(linked_extra),
       added=z['local_problems_added'],TC=z['trade_offs'],PC=z['paradoxes'],tcpc=z['trade_offs']+z['paradoxes'],
       raw=len(raw),known=st['알려진 해법 모으기'],five=len(raw)-st['알려진 해법 모으기'],raw_extra=raw_extra,
       group_jobs=m['grouping_orders'],groups=m['groups'],levels=m['review_levels'],fam1=m['families_per_level'].get('1',0),fam_final=m['families_final_level'],
       unique_link=sum(bool(byraw[ref])for ref in raw),unlinked=sum(not byraw[ref]for ref in raw),more_than_one=sum(len(byraw[ref])>1 for ref in raw),
       mentioned=n,implicit=len(reps)-n,single=sum(i==1 for i in members),large10=sum(i>=10 for i in members),max_group=max(members),
       N=len(reps),mixed=mixed,extra_only=extra_only,U=len(ep.pg(q,c)),
       outputs=ep.obj(d/'run.json')['output_tokens_total'])
    assert r['raw']==r['unique_link']+r['unlinked']
    r['extra_dispatch']=sum('-IFR' in uid for uid in dispatched)
    r['mapping_rows_with_d2']=sum(any(root(k) and inv[k][0]==2 for k in ma['resource_ids']) for o,v in orders for ma in v['resource_mappings'])
    r['mergereview_delta']=r['fam_final']-r['fam1']
    r['unreviewed_linked']=sum(not rep['mentioned_in_review'] and bool(rep['raw_refs']) for rep in reps.values())
    r['singles']=sum(rep['raw_idea_count']==1 for rep in reps.values())
    r['known_only']=sum(rep['origin_ideation']=='known_only'for rep in reps.values())
    out.append(r)
    trials[q,c]=r

def write(name,data):
 if len(sys.argv)<3:return
 dest=pathlib.Path(sys.argv[2]);dest.mkdir(exist_ok=True,parents=True)
 with open(dest/(name+'.csv'),'w',encoding='utf-8-sig',newline='')as o:
    w=csv.DictWriter(o,fieldnames=list(data[0]));w.writeheader();w.writerows(data)
write('runs',out);write('scopes',scrows)
write('d2_pairs',[dict(zip(['q','arm','scope','local_id','resource_a','resource_b','raw_ref','representative_ids'],r)) for r in trace])
results=[];vs=[]
for k in list(out[0])[2:]:
 sums=[sum(trials[q,c][k]for q in ep.qs)for c in 'ABCD']
 r=[];l=[]
 for q in ep.qs:
    a,b,c,d=[trials[q,j][k]for j in 'ABCD'];r.append((a+b-c-d)/2);l.append((a-b+c-d)/2)
    vs.append(dict(q=q,measure=k,A=a,B=b,C=c,D=d,depth=r[-1],IFR=l[-1]))
 results.append(dict(measure=k,**dict(zip('ABCD',sums)),depth=mean(r),pos_R=sum(i>0 for i in r),neg_R=sum(i<0 for i in r),IFR=mean(l),pos_L=sum(i>0 for i in l),neg_L=sum(i<0 for i in l)))
write('contrasts',results);write('by_question',vs)
print(json.dumps(results,ensure_ascii=False,indent=2))

