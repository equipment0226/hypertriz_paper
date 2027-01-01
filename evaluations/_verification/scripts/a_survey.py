import csv,sys,os,glob,json
S=sys.argv[1]
qs=sorted(d for d in os.listdir(S+'/rp') if d.startswith('Q-'))
T={};labels={}
for q in qs:
    t=json.load(open(f'{S}/rp/{q}/logs/run_terminal.json',encoding='utf-8-sig'))['attributes']
    for a,v in t['agent_usage'].items(): T.setdefault(a,{})[q]=(v['calls'],v['reused'],v['failed'])
    e=t['execution_summary']
    print(q,t.get('replay_source_run_id'),{k:v for k,v in e.items() if k!='unfinished'})
    for u in e['unfinished']: print('    ',u)
print('agent',*[q[2:] for q in qs],sep='\t')
for a,r in T.items():
    print(a[:22],*['/'.join(map(str,r[q])) if q in r else '-' for q in qs],sep='\t')
