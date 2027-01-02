import sys,json,collections; sys.path.insert(0,sys.argv[2]); from xlsxread import rows
sys.stdout.reconfigure(encoding='utf-8')
r=rows(sys.argv[1]+'/rp/total evalset.xlsx','도출안(1행1안)')[1:]
c=collections.defaultdict(collections.Counter); noq=0
for n,d in r:
    if not d.get('A') or not d.get('C'): noq+=1; print('row without question or solution',n,d); continue
    c[d['A']][(d.get('D') or '').strip()]+=1
Q=['Q%03d'%i for i in list(range(1,15))+[16,17,19,30,31,32]]
tot=collections.Counter()
for q in Q: tot+=c[q]; print(q,dict(c[q]),sum(c[q].values()))
print('20 total',dict(tot),sum(tot.values())); print('Q018',dict(c['Q018']),sum(c['Q018'].values())); print('rows',len(r),'questions',len(c))
# duplicate text
t=collections.Counter((d['A'],d['C']) for n,d in r if d.get('A') in Q); print('duplicate texts',[k for k,v in t.items() if v>1])
nn=collections.Counter((d['A'],d['B']) for n,d in r if d.get('A') in Q); print('duplicate numbers',[k for k,v in nn.items() if v>1])
# compare with the per-question workbooks
o={}
for q in Q+['Q018']:
    a=rows(f'{sys.argv[1]}/rp/{q[0]}-{q[1:]}/{q[0]}-{q[1:]}-original_ideas.xlsx','원문 해결안')
    col=[k for k,v in a[0][1].items() if v and v.strip()=='검증 판정']; k=collections.Counter(d.get(col[0]) for n,d in a[1:] if d.get(col[0])) if col else {}
    o[q]=dict(k)
    if k!=c[q]: print('per-question workbook differs',q,o[q],dict(c[q]))
json.dump({'per_question':{q:dict(c[q]) for q in Q+['Q018']},'total20':dict(tot),'n20':sum(tot.values()),'per_question_workbook':o},open(sys.argv[3],'w',encoding='utf-8'),ensure_ascii=False,indent=1)
