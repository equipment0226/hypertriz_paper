"""post-comparison: DOIs of the effect catalogues against the DOI list; aggregates only. usage: post_db.py S engineering.json business.json (the two catalogue files are not published; their paths were fixed in the script as run)"""
import json,re,sys,csv,collections
S=sys.argv[1]; n=lambda d:d.strip().lower().rstrip('.,;)')
def big(x,p='',o=None):
    o=[] if o is None else o
    if isinstance(x,list):
        o.append((p or '(top)',len(x))) if len(x)>500 else None
    elif isinstance(x,dict):
        if len(x)>500: o.append((p or '(top)',len(x)))
        else: [big(v,p+'/'+str(k)[:20],o) for k,v in x.items()]
    return o
db={}
for k,f in (('engineering',sys.argv[2]),('business',sys.argv[3])):
    t=open(f,encoding='utf-8').read(); db[k]={n(m) for m in re.findall(r'10\.\d{4,9}/[^\s"<>\\]+',t)}; print(k,'distinct DOIs',len(db[k]),'collections',big(json.loads(t)))
O=list(csv.DictReader(open(S+'/rp/evaluations/E-13/doi_occurrences.csv',encoding='utf-8-sig'))); print(list(O[0]))
U={}
for r in O:
    q=next(r[c] for c in r if c in('question','code','q')); 
    if q!='Q-018': U.setdefault(n(r['doi']),r['class'])
al=db['engineering']|db['business']; print(len(U),collections.Counter(('db' if d in al else 'not db',c) for d,c in U.items()))
