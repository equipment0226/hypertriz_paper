"""details: local problems of replayed scopes, unique ids, completion message, tool list given to workers. usage: part_e2.py S scripts out.json"""
import sys,re,json,collections; S=sys.argv[1]; out_path=sys.argv[3]; sys.argv=[sys.argv[0],S,sys.argv[2]]
sys.path.insert(0,sys.argv[2]); import part_e as E; from sess import *
sys.stdout.reconfigure(encoding='utf-8'); out={}; A={}
for n in ['q004_a','q004_b2','q004_c2','q004_d2','q001_a','q001_c']:
    R,acc,iss,final=E.run(n); A[n]=acc
    u={E.lab(i) for i in iss if re.search(r'-U\d+~',i)}
    picks=[v[1] for v in acc.values() if isinstance(v[1],dict) and 'direct' in v[1]]
    bundle=set(); tl=collections.Counter(); mem=0; msgs=[]
    for f,a,ev in load(S+'/eval/sessions/'+n):
        for l in open(f,encoding='utf-8'):
            if '"toolLimits"' in l:
                d=json.loads(l); 
                if a!='main' and isinstance(d.get('toolLimits'),dict): tl[','.join(x.split('__')[-1] for x in d['toolLimits'].get('tools') or [])]+=1
            if '"instructions"' in l and '"AutoMem"' in l: mem+=1
        for ts,t,m,c,d in ev:
            for b in c:
                if b.get('type')=='tool_result':
                    x=rtext(b); 
                    if '# 작업 묶음: 연구할 해법 고르기' in x: bundle|=set(re.findall(r'S\d+(?:-IFR\d+)?-U\d+(?!\d)',x))
                    if a=='main' and ('완료' in x[:200] or '고유 해법' in x): msgs.append(x[:60].replace('\n',' ')+' ... '+' '.join(re.findall(r'[^\n]*고유 해법[^\n]*',x)[:1]))
    out[n]=dict(unique_ids_in_orders=len(u),unique_ids_in_pick_bundle=len(bundle),picked=[len(p['selected']) for p in picks],completion=msgs[-2:],worker_tool_limits=dict(tl),records_with_memory_attachment=mem)
def locs(acc): return {E.lab(k):(k,v[1]['local_problems']) for k,v in acc.items() if isinstance(v[1],dict) and 'local_problems' in v[1]}
for d,s in [('q004_b2','q004_a'),('q004_d2','q004_c2')]:
    X,Y=locs(A[d]),locs(A[s]); z={}
    for k in X:
        src=Y.get(k,(None,[]))[1]; key=lambda p:p.get('local_problem_id')
        z[k]=dict(dest=[(key(p),p.get('is_original_ifr')) for p in X[k][1]],source=[(key(p),p.get('is_original_ifr')) for p in src],dest_equals_source_originals=X[k][1]==[p for p in src if p.get('is_original_ifr') is True],kept_identical=all(p in src for p in X[k][1]),order=X[k][0])
    out[d]['local_problems_vs_source']=z
json.dump(out,open(out_path,'w',encoding='utf-8'),ensure_ascii=False,indent=1)
for n,o in out.items():
    print('##',n); [print('  ',k,v) for k,v in o.items()]
