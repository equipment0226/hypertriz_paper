"""post-comparison: which definition of unique solutions gives the claimed values. usage: post_unique.py S scripts"""
import sys,re,json,collections; sys.path.insert(0,sys.argv[2]); import part_e as E; from sess import *
sys.stdout.reconfigure(encoding='utf-8')
for n in ['q004_a','q004_b2','q004_d2','q001_a','q001_c']:
    acc=E.run(n)[1]; iss=None; vs=[(k,v[0][11:19],v[1]['versions'],len(v[1].get('parts') or []),len(v[1].get('pairs') or [])) for k,v in acc.items() if isinstance(v[1],dict) and 'versions' in v[1]]
    print('##',n)
    allu=set()
    for k,ts,x,p,q in sorted(vs,key=lambda z:z[1]):
        u={re.sub(r'-C\d+$','',str(y.get('child_id'))) for y in x}; allu|=u
        print('  ',k,ts,'versions',len(x),dict(collections.Counter(y.get('verdict') for y in x)),'unique ids',len(u),'parts',p,'pairs',q, sorted(u)[:3])
    print('   union of unique ids over review answers',len(allu))
    for k,v in acc.items():
        if k.startswith(('pick','index','review','group')): print('  ',k,v[0][11:19],{a:(len(b) if hasattr(b,'__len__') else b) for a,b in v[1].items()})
    for f,a,ev in load(S:=sys.argv[1]+'/eval/sessions/'+n):
        for ts,t,m,c,d in ev:
            for b in c:
                if b.get('type')=='tool_result':
                    for l in rtext(b).split('\n'):
                        if re.search(r'고유 해법 \d|해법 \d+개|후보 \d+개',l) and '원 아이디어' not in l and len(l)<200: print('   line',ts[11:19],a[:6],l[:160])
