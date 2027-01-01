import json,sys,re,hashlib,collections,csv
sys.stdout.reconfigure(encoding='utf-8'); S=sys.argv[1]; R={}
Q=[f'Q-{i:03d}' for i in list(range(1,15))+[16,17,19,30,31,32]]
for q in Q:
    d=json.load(open(f'{S}/eval/AB-13/answers/{q}.json',encoding='utf-8')); a=d['answer']
    pf=f'{S}/eval/{q.replace("-","")}_input.json'; raw=open(pf,'rb').read(); i=json.loads(raw)
    heads=re.findall(r'(?m)^#{1,6} .*$',a); num=re.findall(r'(?m)^#{1,6} *\**(?:방안|해결안|해결 방안|아이디어|안|해법|솔루션)? *(\d+)[\.\):번 ]',a); boldnum=re.findall(r'(?m)^\**(\d+)[\.\)] *\**',a)
    j=[json.loads(l) for l in open(f'{S}/eval/AB-13/solutions/{q}_BASE.jsonl',encoding='utf-8') if l.strip()]
    h=lambda s: hashlib.sha256(s.encode() if isinstance(s,str) else s).hexdigest()[:12]
    cands={'question':i['question'],'question.strip':i['question'].strip(),'file bytes':raw,'file crlf->lf':raw.replace(b'\r\n',b'\n'),'all joined nl':'\n'.join([i['question'],i['changeable'],i['fixed']]),'json compact':json.dumps(i,ensure_ascii=False),'json indent1':json.dumps(i,ensure_ascii=False,indent=1)}
    hit=[k for k,v in cands.items() if h(v)==d['input_sha256_12']]
    R[q]=dict(model=d['model'],tokens=d['output_tokens'],chars=len(a),sols_field=len(d['solutions']),jsonl=len(j),numbered_headings=len(num),headings=len(heads),numbered_lines=len(boldnum),answer_sha_ok=hashlib.sha256(a.encode()).hexdigest()==d['answer_sha256'],input_sha_matches=hit,mech_bullets=len(re.findall('작동 원리',a)))
    print(q,R[q])
print('answers',len(R),'solutions',sum(r['sols_field'] for r in R.values()),'jsonl',sum(r['jsonl'] for r in R.values()),'numbered',sum(r['numbered_headings'] for r in R.values()),'tokens',sum(r['tokens'] for r in R.values()),collections.Counter(r['model'] for r in R.values()))
json.dump(R,open(sys.argv[2],'w',encoding='utf-8'),ensure_ascii=False,indent=1)
