"""Part A. usage: part_a.py S scripts_dir out.json"""
import sys,os,json,csv,re,html,statistics as st,collections
S=sys.argv[1]; sys.path.insert(0,sys.argv[2]); from xlsxread import rows
sys.stdout.reconfigure(encoding='utf-8')
Q=[f'Q-{i:03d}' for i in list(range(1,15))+[16,17,19,30,31,32]]
G={'pre_eng':['2. Pre-research(Eng)'],'pre_biz':['2. Pre-research(business)'],
 'scopes_eng':['3. Research Analysis1'],'scopes_biz':['3. Research Analysis'],
 'func_eng':['3. Function bot'],'func_biz':['3. Function bot (biz)'],'trend':['4. Trend bot','4. Trend bot (biz)'],
 'tradeoffs':['1. TC bot1','1. TC bot'],'paradoxes':['2. PC bot1','2. PC bot'],'pc_solver':['PC solver','PC solver1'],
 'merge_calls':['merge1'],'fos':['FOS Bot'],'effect':['Effect Bot'],'deep':['Deep research1'],'review':['Solution Simulator'],
 'known':['5. Known solution bot','5. Known solution bot (biz)'],'std':['Standard solver','Standard solver (biz)'],'trim':['Trimming solver','Trimming solver (biz)']}
res={};names=set()
for q in Q:
    t=json.load(open(f'{S}/rp/{q}/logs/run_terminal.json',encoding='utf-8-sig'))['attributes']; u=t['agent_usage']; e=t['execution_summary']; names|=set(u)
    # second copy of the same numbers
    c2={r['agent']:r for r in csv.DictReader(open(f'{S}/rp/{q}/logs/agent_usage.csv',encoding='utf-8-sig'))}
    assert set(c2)==set(u) and all(int(c2[a]['calls'])==u[a]['calls'] and int(c2[a]['reused'])==u[a]['reused'] for a in u),q
    f=lambda k,key=None: sum((u[a]['calls']+u[a]['reused']) if key is None else u[a][key] for a in u if a in G[k])
    d={k:f(k) for k in G}
    d['pre_biz']=sum(v['calls']+v['reused'] for a,v in u.items() if a.startswith('2. Pre-research(b'))
    d['known']=sum(v['calls']+v['reused'] for a,v in u.items() if a.startswith('5. Known'))
    d['problems_set_up']=d['pre_eng']+d['pre_biz']
    d['pre_failed']=sum(v['failed'] for a,v in u.items() if a.startswith('2. Pre-research'))
    d['problems_passed']=d['problems_set_up']-d['pre_failed']
    d['scopes']=d['scopes_eng']+d['scopes_biz']; d['local_rows']=d['func_eng']+d['func_biz']
    for k in('tradeoffs','paradoxes','merge_calls'): d[k+'_failed']=f(k,'failed')
    d['calls_fresh']=sum(v['calls'] for v in u.values()); d['calls_reused']=sum(v['reused'] for v in u.values()); d['calls_failed']=sum(v['failed'] for v in u.values())
    d['calls_plus_reused']=d['calls_fresh']+d['calls_reused']
    d['review_in']=e['simulator_input_count']; d['review_passed_runend']=e['successful_simulation_count']
    w=list(csv.DictReader(open(f'{S}/rp/{q}/logs/late_stage_workers.csv',encoding='utf-8-sig')))
    d['late_rows']=len(w); d['ids_any_late']=len({r['solution_id'] for r in w}); d['ids_fos']=len({r['solution_id'] for r in w if r['agent']=='FOS Bot'})
    d['ids_review_done']=len({r['solution_id'] for r in w if r['agent']=='Solution Simulator' and r['status']=='completed'})
    d['ids_reviewed']=len({r['solution_id'] for r in w if r['agent']=='Solution Simulator'})
    d['effect_output']=sum(int(r['output_count'] or 0) for r in w if r['agent']=='Effect Bot')
    d['fos_output']=sum(int(r['output_count'] or 0) for r in w if r['agent']=='FOS Bot')
    d['effect_done']=sum(r['status']=='completed' for r in w if r['agent']=='Effect Bot')
    ids={r['solution_id'] for r in w}; d['distinct_scopes_in_ids']=len({i.split('-')[0] for i in ids}); d['distinct_paths_in_ids']=len({re.sub(r'-U\d+.*','',i) for i in ids})
    for L in 'SB': d['max_'+L]=max([int(m.group(1)) for i in ids if (m:=re.match(L+r'(\d+)',i))] or [0])
    h=open(f'{S}/rp/{q}/{q}_totalreport.html',encoding='utf-8').read()
    x=re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>',' ',re.sub(r'(?s)<(style|script).*?</\1>','',h))))
    m=re.search(r'(?:원 아이디어|Original ideas) ([\d,]+) Distinct solutions ([\d,]+) Researched in depth ([\d,]+)',x)
    d['raw_ideas'],d['html_distinct'],d['html_researched']=[int(g.replace(',','')) for g in m.groups()]
    d['html_perspectives']=int(re.search(r'(\d+) problem perspectives?',x).group(1)); d['html_child_cards']=len(re.findall(r'hx-child-card',h))
    d['ideas_sheet']=len([r for r in rows(f'{S}/rp/{q}/{q}_ideas.xlsx')[1:] if r[1].get('E')])
    i=json.load(open(f'{S}/eval/{q.replace("-","")}_input.json',encoding='utf-8'))
    d['len_question']=len(i['question']); d['len_all3']=len(i['question'])+len(i['changeable'])+len(i['fixed'])
    d['business_lane']=d['pre_biz']>0
    res[q]=d
keys=list(res['Q-001'])
tot={k:sum(res[q][k] for q in Q) for k in keys}
per=lambda a,b:[res[q][a]/res[q][b] for q in Q]
def s(v): return dict(median=round(st.median(v),3),min=round(min(v),3),max=round(max(v),3))
der={'business_lane':[q for q in Q if res[q]['business_lane']]}
for nm,a in [('calls_fresh','calls_fresh'),('calls_plus_reused','calls_plus_reused')]:
    der[f'{nm}_per_local_row']={'overall':round(tot[a]/tot['local_rows'],3),**s(per(a,'local_rows'))}
Q19=[q for q in Q if q!='Q-001']
der['calls_fresh_per_local_row_excl_Q001']={'overall':round(sum(res[q]['calls_fresh'] for q in Q19)/sum(res[q]['local_rows'] for q in Q19),3)}
der['scopes_per_problem_setup']=s(per('scopes','problems_set_up')); der['scopes_per_problem_passed']=s(per('scopes','problems_passed'))
der['local_rows_per_scope']=s(per('local_rows','scopes')); der['raw_per_local_row']=s(per('raw_ideas','local_rows'))
for k in('problems_set_up','problems_passed','scopes','local_rows','raw_ideas','tradeoffs','paradoxes','merge_calls','fos','html_distinct','review_in','ideas_sheet','calls_fresh','calls_plus_reused','len_question','len_all3'): der['per_question_'+k]=s([res[q][k] for q in Q])
json.dump({'per_question':res,'total':tot,'derived':der},open(sys.argv[3],'w',encoding='utf-8'),ensure_ascii=False,indent=1)
print(sorted(names)); print('k',*[q[2:] for q in Q],'TOT',sep='\t')
for k in keys: print(k[:20],*[res[q][k] for q in Q],tot[k],sep='\t')
print(json.dumps(der,indent=0))
