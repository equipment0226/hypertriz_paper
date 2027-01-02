import sys,re,html
S=sys.argv[1]; sys.stdout.reconfigure(encoding='utf-8')
for q in sys.argv[2:]:
    t=open(f'{S}/rp/{q}/{q}_totalreport.html',encoding='utf-8').read()
    x=re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>',' ',re.sub(r'(?s)<(style|script).*?</\1>','',t))))
    for p in ['아이디어 \d','Distinct','distinct','[Rr]aw','deduplic','병합','researched in dep','consulted']:
        for m in list(re.finditer(p,x))[:4]: print(q,p,'|',x[max(0,m.start()-60):m.end()+90])
