"""JA-01. Offline extraction, masking, linkage and descriptive summaries. No API calls."""
import csv, sys, hashlib, json, tarfile, statistics, itertools
from pathlib import Path
from collections import Counter, defaultdict
import openpyxl
here=Path(__file__).resolve().parent
root=here.parents[1]
st=root/'evaluations'/'RAILWAY-STAGES'
def read(p):
    with p.open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def write(p,rows):
    with p.open('w',encoding='utf-8-sig',newline='')as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader();w.writerows(rows)
def sha(s):return hashlib.sha256(s.encode('utf-8')).hexdigest()
def text(s):return ' '.join(str(s or '').split())
def make():
    sheet=openpyxl.load_workbook(root/'total evalset.xlsx',read_only=True,data_only=True).worksheets[0]
    query={'Q-'+str(v[0])[-3:]:[text(z)for z in v[3:6]] for v in sheet.values if str(v[0]).startswith('Q')}
    t={}
    for a in sorted(st.glob('Q-???.tar.xz')):
        q=a.name[:5]
        if q=='Q-018':continue
        with tarfile.open(a) as arc:
            for m in arc:
                if not m.isfile() or not Path(m.name).name.startswith('09_representatives') or not m.name.endswith('.jsonl'):continue
                for row in arc.extractfile(m):
                    v=json.loads(row)
                    key=q,v['unique_id']
                    assert key not in t
                    assert text(v['title']) and text(v['summary'])
                    t[key]=dict(q=q,uid=key[1],sample_order=sha('|'.join(['HTR-JA01-07',*key])),title=text(v['title']),summary=text(v['summary']))
    assert len(t)==1644 and len({q for q,i in t})==20
    order=sorted({q for q,i in t},key=lambda q:sha('HTR-JA01-07|'+q))
    cards=[]
    for g,q in enumerate(order):
        picked=sorted((v for (j,i),v in t.items()if j==q),key=lambda v:v['sample_order'])[:6]
        for v in picked:
            v['blind']=f'{len(cards)+1:03}'
            v['card']=dict(blind=v['blind'],question=query[q][0],changeable=query[q][1],fixed=query[q][2],title=v['title'],summary=v['summary'])
            v['input_sha256']=sha(json.dumps(v['card'],ensure_ascii=False,sort_keys=True,separators=(',',':')))
            cards.append(v['card'])
    return t,cards
if __name__=='__main__':
    t,cards=make()
    if sys.argv[1:2]==['cards']:
        for i,v in enumerate(cards):
            if i%6==0: print('Q',v['question'],'E',v['changeable'],'F',v['fixed'])
            print(v['blind'],v['title'],'|',v['summary'])
        sys.exit()
    if sys.argv[1:2] not in (['verify'],['export']):
        raise SystemExit('Use cards, verify, or export')
    tags=read(here/'ratings.csv')
    assert [j['blind']for j in tags]==[v['blind']for v in cards] and len(tags)==120
    keyed={x['blind']:x for x in tags}
    votes=defaultdict(dict)
    for a in read(root/'evaluations/MA/merged/merged.csv'):
        if a['module']=='MA-06' and a['group']=='regular':
            _,q,child=a['id'].split('|')
            assert a['criterion'] not in votes[q,child]
            votes[q,child][a['criterion']]=int(a['verdict'])
    assert len(votes)==400 and all(set(x)=={'G','C','M'} for x in votes.values())
    match={(r['q'],r['representative']):r for r in read(st/'results/matched.csv')}
    parents={(r['question'],r['merged_id']):r for r in read(root/'paper/inputs/parents.csv')}
    assert match.keys()==parents.keys()==t.keys()
    rows=[]
    for k in sorted(t):
        v=t[k]; p=parents[k]; a=match[k]
        vals=votes.get((v['q'],p['child_id']),{})
        label=''
        if vals:
            g,c,m=(vals[z]for z in 'GCM')
            label='goal_or_constraint' if not(g and c) else ['mechanism_0','mechanism_1','pass'][m]
        bid=v.get('blind',''); j=keyed.get(bid,{}); verdict=''
        if j:
            assert j['input_sha256']==v['input_sha256'] and j['reason'] and j['type'] in ('P','O','I','B')
            s=[int(j[z])for z in ('fit','constraint','link')]
            assert all(x in (0,1,2)for x in s)
            verdict=['rework','clarify','review'][min(s)]
        rows.append(dict(q=k[0],unique_id=k[1],child_id=p['child_id'],recommended=p['first_page'],literature=a['match'],origins=a['origins'],ma_G=vals.get('G',''),ma_C=vals.get('C',''),ma_M=vals.get('M',''),ma_class=label,blind=bid,ja_class=verdict,ja_type=j.get('type','')))
    assert sum(bool(v['ma_class'])for v in rows)==400
    assert sum(v['ma_class']=='pass' for v in rows)==22
    assert sum(bool(v['ja_class'])for v in rows)==120
    assert sum(not v['child_id'] for v in rows)==79
    def describe(group,z):
        ma=Counter(x['ma_class']for x in z if x['ma_class'])
        ja=Counter(x['ja_class']for x in z if x['ja_class'])
        typ=Counter(x['ja_type']for x in z if x['ja_type'])
        return dict(group=group,N=len(z),ma_n=sum(ma.values()),ma_goal_or_constraint=ma['goal_or_constraint'],ma_m0=ma['mechanism_0'],ma_m1=ma['mechanism_1'],ma_pass=ma['pass'],ja_n=sum(ja.values()),ja_review=ja['review'],ja_clarify=ja['clarify'],ja_rework=ja['rework'],P=typ['P'],O=typ['O'],I=typ['I'],B=typ['B'],overlap=sum(bool(x['ja_class'] and x['ma_class'])for x in z))
    sums=[describe('all',rows)]
    for g in ('literature','origins','recommended','q'):
        for k,b in itertools.groupby(sorted(rows,key=lambda v:v[g]),key=lambda v:v[g]):
            sums.append(describe(g+'_'+k,list(b)))
    assert all(r['ja_n']==6 for r in sums if r['group'].startswith('q_'))
    for n,z in [('links',rows),('summary',sums)]:
        f=here/(n+'.csv')
        if sys.argv[1]=='export':write(f,z)
        else:assert read(f)==[{k:str(v)for k,v in r.items()}for r in z],n
    print(sums[0])
    print('Cards, keys and counts agree. This checks the recorded judgments, not their truth.')
