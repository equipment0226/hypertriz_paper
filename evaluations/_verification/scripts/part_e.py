"""usage: part_e.py S scripts out.json"""
import sys,re,json,collections,os,datetime,glob,csv
S=sys.argv[1]; sys.path.insert(0,sys.argv[2]); from sess import *
sys.stdout.reconfigure(encoding='utf-8')
RUNS=[('q004_a','Q-004_A'),('q004_b2','Q-004_B'),('g_q004-b',None),('q004_c2','Q-004_C'),('q004_d2','Q-004_D'),('q001_a','Q-001_A'),('q001_c','Q-001_C')]
OID=r'[A-Za-z][\w-]*~\w+'
lab=lambda i:i.split('~')[0]
def section(x,h):
    i=x.find(h)
    if i<0: return ''
    j=re.search(r'\n#{1,2} ',x[i+5:]); return x[i:i+5+j.start()] if j else x[i:]
DEC=json.JSONDecoder(strict=False)
parse_mode=collections.Counter()
def parse(s):
    """strict JSON first; then control characters allowed; then one object per order id located in the text"""
    if isinstance(s,dict): parse_mode['object']+=1; return s
    try: v=json.loads(s); parse_mode['strict']+=1; return v if isinstance(v,dict) else None
    except Exception: pass
    try: v=json.loads(s,strict=False); parse_mode['control characters']+=1; return v if isinstance(v,dict) else None
    except Exception: pass
    out={}
    for m in re.finditer(r'"('+OID+r')"\s*:\s*',s):
        try: out.setdefault(m.group(1),DEC.raw_decode(s,m.end())[0])
        except Exception: pass
    miss=[m for m in re.finditer(r'"('+OID+r')"\s*:\s*\{',s) if m.group(1) not in out]; rep=0
    for m in miss:
        v=brackets(s[m.end()-1:])
        if v is not None: out.setdefault(m.group(1),v); REPAIRED.add(m.group(1)); rep+=1
    parse_mode['bracket repair' if rep else 'per order' if out else 'failed']+=1
    return out or None
REPAIRED=set()
def brackets(x):
    """my own repair, for answers whose closing brackets are wrong: close what is open, drop a closer with no opener, stop when the first object closes"""
    st=[];o=[];q=False;e=False
    for ch in x:
        if q:
            o.append(ch)
            if e: e=False
            elif ch=='\\': e=True
            elif ch=='"': q=False
            continue
        if ch=='"': q=True; o.append(ch)
        elif ch in '{[': st.append(ch); o.append(ch)
        elif ch in '}]':
            op='{' if ch=='}' else '['
            if op not in st: continue
            while st[-1]!=op: o.append('}' if st.pop()=='{' else ']')
            st.pop(); o.append(ch)
            if not st: break
        else: o.append(ch)
    while st: o.append('}' if st.pop()=='{' else ']')
    try: return json.loads(''.join(o),strict=False)
    except Exception: return None
def sig(v):
    if not isinstance(v,dict): return 'x'
    k=set(v); 
    if 'applications' in v: k|={y for x in v['applications'][:1] if isinstance(x,dict) for y in x if y in('trend_id','standard_code','candidate_id')}
    return '+'.join(sorted(k-{'scope_id'}))
def run(n):
    R=dict(models_main=collections.Counter(),models_workers=collections.Counter(),tools_main=collections.Counter(),tools_workers=collections.Counter(),tool_errors=collections.Counter())
    issued={};accepted={};returned=collections.Counter();failed={};unused=collections.Counter();unparsed=[];recsum=0;tok={};tokmain={};bytype=collections.Counter();mism=[];launch=[];final='';files=[];worker_of={};wsub={};first={};alltok=collections.Counter()
    subs=[]
    for f,a,ev in load(f'{S}/eval/sessions/{n}'):
        files.append((os.path.relpath(f,S+'/eval/sessions').replace('\\','/'),datetime.datetime.fromtimestamp(os.path.getmtime(f)).strftime('%H:%M:%S')))
        use={};side='main' if a=='main' else 'workers'; seen=set()
        for ts,t,m,c,d in ev:
            if t=='assistant':
                i=m.get('id'); o=(m.get('usage') or {}).get('output_tokens') or 0
                if i not in seen: R['models_'+side][m.get('model')]+=1; seen.add(i)
                T=tokmain if a=='main' else tok; T[i]=max(T.get(i,0),o); alltok[side]+=o
            for b in c:
                if b.get('type')=='tool_use':
                    if b['id'] in use: continue
                    use[b['id']]=b; nm=b['name']; R['tools_'+side][re.sub(r'^mcp__[0-9a-f-]+__','mcp:',nm)]+=1
                    if nm=='Agent': launch.append((ts,b['input'].get('description'),b['input'].get('subagent_type')))
                    if nm.endswith('triz_submit'): subs.append((ts,a,b))
                elif b.get('type')=='tool_result':
                    u=use.get(b['tool_use_id']); x=rtext(b)
                    if not u: continue
                    if b.get('is_error') or x.startswith('Error:'): R['tool_errors'][side+':'+u['name'].split('__')[-1]]+=1
                    for l in re.findall(r'(?m)^낼 order_id: (.*)$',x):
                        for i in re.findall(OID,l): issued.setdefault(i,ts)
                    if a=='main' and '# 완료' in x: final=x
                    if u['name'].endswith('triz_submit'):
                        head=x
                        ret=set(re.findall(r'(?m)^('+OID+r') \(',section(x,'## 고칠 답'))); fl=set(re.findall(r'(?m)^- ('+OID+')',section(x,'## 실패로 기록한 주문'))); un=set(re.findall(r'(?m)^- ([^\s:]+):',section(x,'## 쓰지 않은 답')))
                        N=re.search(r'답 (\d+)개를 기록',x); N=int(N.group(1)) if N else 0; recsum+=N
                        returned.update(ret); unused.update(un)
                        for i in fl: failed[i]=ts
                        p=parse(u['input'].get('answers'))
                        if p is None: unparsed.append((a[:8],ts,N)); continue
                        ok=[k for k in p if k not in ret and k not in fl and k not in un and not x.startswith('Error')]
                        if len(ok)!=N: mism.append((a[:8],ts[11:19],len(ok),N,x[:120].replace('\n',' / ')))
                        for k in ok:
                            if N: accepted.setdefault(k,(ts,p[k],a[:8]))
        if a!='main' and ev: first[a]=ev[0][0]
    R.update(files=files,workers=len(first),launched=len(launch),agent_types=dict(collections.Counter(x[2] for x in launch)))
    L=sorted(launch); rounds=[]
    # a round = launches not separated by another triz call of the leading session
    R['rounds_by_time_gap']=1+sum(1 for p,q in zip(L,L[1:]) if (datetime.datetime.fromisoformat(q[0].replace('Z','+00:00'))-datetime.datetime.fromisoformat(p[0].replace('Z','+00:00'))).total_seconds()>60) if L else 0
    R['orders']=dict(issued=len(issued),issued_labels=len({lab(i) for i in issued}),accepted_parsed=len(accepted),accepted_server_sum=recsum,returned_events=sum(returned.values()),returned_orders=len(returned),failed=len(failed),failed_ids=sorted(failed),unused_events=sum(unused.values()),unparsed_submissions=len(unparsed),count_mismatch=mism[:12],n_mismatch=len(mism),issued_not_accepted_or_failed=sorted(i for i in issued if i not in accepted and i not in failed),accepted_not_issued=sorted(i for i in accepted if i not in issued)[:20])
    R['tokens']=dict(workers_once_per_id=sum(tok.values()),main_once_per_id=sum(tokmain.values()),sum_over_lines=dict(alltok))
    R['span']=[min(first.values())if first else None]
    return R,accepted,issued,final
def stages(acc):
    C=collections.Counter(); depth=collections.Counter(); raw=collections.Counter()
    for i,(ts,v,w) in acc.items():
        if not isinstance(v,dict): C['non_dict']+=1; continue
        if 'resource_catalog' in v:
            depth.update(r.get('depth') for r in v['resource_catalog']); C['problem_sets']+=len(v.get('problem_sets') or []); C['scopes_listed']+=sum(len(s.get('scopes') or []) for s in v.get('problem_sets') or []); C['scope_analysis_answers']+=1
        if 'problems' in v and 'baseline' in v: C['problems']+=len(v['problems'])
        if 'selected' in v and 'direct' not in v: C['scopes_selected']+=len(v['selected'])
        if 'selected' in v and 'direct' in v: C['picked_for_research']+=len(v['selected'])
        if 'local_problems' in v:
            C['scopes_analysed']+=1
            for p in v['local_problems']:
                C['local_original' if p.get('is_original_ifr') is True else 'local_added']+=1; C['trade_offs']+=len(p.get('trade_offs') or []); C['paradoxes']+=len(p.get('paradoxs') or [])
        if 'ideas' in v: raw['tc' if 'tc_id' in v else 'pc']+=len(v['ideas'])
        if 'solutions' in v and 'goal_terms' in v: raw['known']+=len(v['solutions'])
        if 'applications' in v:
            for x in v['applications']: raw['trend' if 'trend_id' in x else 'standard' if 'standard_code' in x else 'trimming' if 'candidate_id' in x else 'other']+=1
        if 'groups' in v: C['group_answers']+=1; C['groups']+=len(v['groups']); C['group_variants']+=sum(len(g.get('variants') or []) for g in v['groups'])
        if 'child_results' in v: C['review_answers']+=1
        if 'child_research' in v: C['deep_answers']+=1
    return dict(counts=dict(C),depth={str(k):v for k,v in depth.items()},raw=dict(raw),raw_total=sum(raw.values()))
def replay(dst,acc,A):
    """the worker sub-1 of the first round is the replay worker (agent type triz-replay-*)"""
    ws=collections.defaultdict(list)
    for k,(ts,v,w) in acc.items(): ws[w].append((ts,k))
    first=min(ws,key=lambda w:min(ws[w])[0]); r=[]
    for ts,k in sorted(ws[first]):
        v=acc[k][1]; q=(lab(k),sig(v)); d=''
        if q in A and A[q][1]!=v: d=','.join(x for x in v if A[q][1].get(x)!=v[x])
        r.append((k,ts[11:19],q[1][:40],'identical' if q in A and not d and A[q][1]==v else 'DIFFERENT in '+d if q in A else 'label+stage not in source','same order id' if k in SRC else ''))
    return dict(worker=first,answers=r)
if __name__=='__main__':
    out={};ACC={}
    for n,c in RUNS:
        R,acc,iss,final=run(n); ACC[n]=acc; R['stages']=stages(acc); R['parse_mode']=dict(parse_mode); parse_mode.clear(); R['repaired_ids']=sorted(REPAIRED&set(acc)); REPAIRED.clear(); m=re.search(r'원 아이디어 ([\d,]+)개 → 고유 해법 ([\d,]+)개 → 심층 연구 ([\d,]+)개',final); R['final_line']=m.groups() if m else None
        # collected answers versus session answers
        if c and os.path.isdir(f'{S}/eval/collected2/{c}'):
            fs={os.path.basename(f)[:-5]:json.load(open(f,encoding='utf-8')) for f in glob.glob(f'{S}/eval/collected2/{c}/answers/*.json')}
            R['collected']=dict(files=len(fs),same_as_session=sum(1 for k in fs if k in acc and acc[k][1]==fs[k]),differ=[k for k in fs if k in acc and acc[k][1]!=fs[k]],only_collected=[k for k in fs if k not in acc],only_session=[k for k in acc if k not in fs],mtime_orders_csv=datetime.datetime.fromtimestamp(os.path.getmtime(f'{S}/eval/collected2/{c}/orders.csv')).strftime('%H:%M:%S')); R['stages_from_collected']=stages({k:(0,v,0) for k,v in fs.items()})
            R['orders_csv']=dict(collections.Counter(r['outcome'] for r in csv.DictReader(open(f'{S}/eval/collected2/{c}/orders.csv',encoding='utf-8-sig'))))
        out[n]=R
    for dst,src in [('q004_b2','q004_a'),('g_q004-b','q004_a'),('q004_d2','q004_c2'),('q001_c','q001_a')]:
        A={(lab(k),sig(v[1])):v for k,v in ACC[src].items()}; same=[];diff=[];new=[]
        globals()['SRC']=set(ACC[src])
        for k,v in ACC[dst].items():
            q=(lab(k),sig(v[1]))
            if q in A: (same if A[q][1]==v[1] else diff).append(k)
            else: new.append(k)
        out[dst]['vs_source']=dict(source=src,same=len(same),different=len(diff),label_not_in_source=len(new),same_workers=dict(collections.Counter(ACC[dst][k][2] for k in same)),same_ids=sorted(same),replay_worker=replay(dst,ACC[dst],A))
    json.dump(out,open(sys.argv[3],'w',encoding='utf-8'),ensure_ascii=False,indent=1,default=str)
    for n in out:
        r=dict(out[n]); r.pop('files'); print('#####',n); print(json.dumps(r,ensure_ascii=False,default=str)[:5200])
