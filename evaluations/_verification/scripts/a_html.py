import sys,re,html,os
S=sys.argv[1]; sys.stdout.reconfigure(encoding='utf-8')
for q in sorted(d for d in os.listdir(S+'/rp') if d.startswith('Q-')):
    t=open(f'{S}/rp/{q}/{q}_totalreport.html',encoding='utf-8').read()
    strip=lambda x: re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>',' ',x))).strip()
    stats=[strip(m) for m in re.findall(r'(?s)class="hx-problem-stats".*?(?=<div class="hx-problem-body"|class="hx-problem-body")',t)]
    txt=strip(re.sub(r'(?s)<(style|script).*?</\1>','',t))
    m=re.search(r'(\d+) problem perspectives?',txt)
    k=re.search(r'원 아이디어.{0,140}',txt)
    print(q,m and m.group(0),'|',k and k.group(0),'|',[s[:160] for s in stats])
