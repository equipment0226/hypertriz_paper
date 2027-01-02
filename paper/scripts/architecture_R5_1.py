"""Count stored jobs, not API requests. Run with ROOT and optionally a folder with the extracted Q-xxx archives."""
import sys,csv,json
from pathlib import Path
from collections import Counter
if not __debug__: raise RuntimeError('enable assertions')
root=Path(sys.argv[1])
here=Path(__file__).resolve().parent
def read(p):
    with p.open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def records(p):
    with p.open(encoding='utf8') as f:
        for line in f:
            if line.strip():yield json.loads(line)
cases=read(here/'stage/questions.csv')
branches=read(here/'stage/branches.csv')
groups={'regular':Counter(),'Q-018':Counter()}
per={}
for row in cases:
    q=row['q'];a=Counter()
    for r in read(root/q/'logs/agent_usage.csv'):
        name=r['agent']
        if name in ['Reader Needs','5. Known solution bot','5. Known solution bot (biz)','FOS Bot','Effect Bot','Deep research1']:
            if 'Known solution bot' in name:name='Known'
            for k in ['calls','reused','failed']:a[name+' '+k]+=int(r[k])
    assert a['Reader Needs calls']+a['Reader Needs reused']==1
    assert a['Known calls']+a['Known reused']==int(row['pre'])
    for n in ['FOS Bot','Effect Bot','Deep research1']:
        assert a[n+' calls']==int(row['N']) and not a[n+' reused']
    a['known raw']=sum(int(b['KNOWN'])for b in branches if b['q']==q)
    a['other raw']=int(row['raw'])-a['known raw']
    a['local']=int(row['local_count']);a['processed']=int(row['pre'])
    if len(sys.argv)>2:
        folder=Path(sys.argv[2])/q
        loc=[r for path in folder.glob('06_local_*.jsonl') for r in records(path)]
        assert len(loc)==a['local']
        ids={r['problem_id'] for r in loc}
        known=[r for r in records(folder/'07_raw.jsonl')if r['source']=='KNOWN']
        assert len(ids)==a['processed'] and len(known)==a['known raw']
        assert {r['problem_id'] for r in known}<=ids
        a['problems yielding known ideas']=len(set(r['problem_id'] for r in known))
        a['problem-scope pairs for known ideas']=len(set((r['problem_id'],r['scope_id'])for r in known))
    groups['Q-018' if q=='Q-018'else 'regular'].update(a)
    per[q]=a
runs=json.loads((here/'plan_R5.json').read_text())['records']
jobs=Counter();failed=[]
for t in runs:
    if t['run']=='BASE':continue
    path,=(root/'evaluations/runs').glob('*'+t['id']+'/orders.csv')
    for j in read(path):
        if j['stage'] not in ['읽는 사람이 찾을 것','알려진 해법 모으기','자원과 범위 분석','다른 분야 해법 찾기','과학효과 적용','심층 연구']: continue
        jobs[j['stage']+' '+j['outcome']]+=1
        if j['stage']=='읽는 사람이 찾을 것' and j['outcome']=='failed':failed.append([t['question'],t['run']])
assert failed==[['Q-004','C']]
print(json.dumps(dict(operations=groups,selected_AB_jobs=jobs,failed_internal_note=failed,by_case=per),ensure_ascii=False,indent=2))

