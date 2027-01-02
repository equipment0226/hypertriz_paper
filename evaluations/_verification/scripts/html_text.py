import sys,re,html
t=open(sys.argv[1],encoding='utf-8').read()
t=re.sub(r'(?s)<(style|script).*?</\1>','',t)
t=re.sub(r'<[^>]+>','\n',t); t=html.unescape(t); t=re.sub(r'\s*\n\s*','\n',t)
sys.stdout.reconfigure(encoding='utf-8'); a,b=int(sys.argv[2]),int(sys.argv[3]); print(len(t)); print(t[a:b])
