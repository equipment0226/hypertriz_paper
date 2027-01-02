"""usage: c_registry.py S out_prefix  -- registry status per unique DOI and a reading sheet (no class/decision columns)"""
import csv,json,glob,sys,re,collections,hashlib
sys.stdout.reconfigure(encoding='utf-8')
S,out=sys.argv[1:3]
occ=list(csv.DictReader(open(S+'/rp/evaluations/E-13/doi_occurrences.csv',encoding='utf-8-sig')))
raw={}
for f in glob.glob(S+'/rp/evaluations/E-13/raw/*.json'):
    j=json.load(open(f,encoding='utf-8')); raw[j['doi'].lower()]=j
def status(j):
    h=j['handle']; c=j.get('crossref') or {}; d=j.get('datacite') or {}
    hb=h.get('body'); rc=hb.get('responseCode') if isinstance(hb,dict) else None
    m=c.get('body',{}).get('message') if isinstance(c.get('body'),dict) else None
    title=None;meta=''
    if c.get('http')==200 and isinstance(m,dict):
        title=' / '.join(m.get('title') or [])+(' : '+' '.join(m.get('subtitle')) if m.get('subtitle') else '')
        y=(m.get('issued',{}).get('date-parts') or [[None]])[0][0]
        au=', '.join(a.get('family') or a.get('name') or '' for a in (m.get('author') or m.get('editor') or [])[:4])
        meta=f"{au} | {y} | {' / '.join(m.get('container-title') or [])} v{m.get('volume')} p{m.get('page')} | {m.get('type')}"
        if m.get('update-to'): meta+=' | UPDATE'
    elif d.get('http')==200:
        a=d['body']['data']['attributes']; title=' / '.join(t['title'] for t in a['titles']); meta=f"{', '.join(c['name'] for c in a['creators'][:4])} | {a.get('publicationYear')} | {a.get('publisher')} | datacite"
    return dict(handle_http=h.get('http'),rc=rc,crossref=c.get('http'),datacite=d.get('http'),title=title,meta=meta)
st={k:status(j) for k,j in raw.items()}
json.dump(st,open(out+'_status.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
if __name__=='__main__':
    print('raw',len(raw)); print(collections.Counter((s['handle_http'],s['rc'],s['crossref'],s['datacite'],s['title'] is not None) for s in st.values()))
    o20=[o for o in occ if o['question']!='Q-018']; u=sorted({o['doi'].lower() for o in o20}); uall={o['doi'].lower() for o in occ}
    print('occ',len(occ),'occ20',len(o20),'unique20',len(u),'unique all',len(uall),'case-sensitive 20',len({o['doi'] for o in o20}),'missing raw',[d for d in uall if d not in raw],'raw not in occ',len(set(raw)-uall), 'Q18',len({o['doi'].lower() for o in occ if o['question']=='Q-018'}))
    print('20:',collections.Counter((st[d]['rc'],st[d]['crossref'],st[d]['datacite'],st[d]['title'] is not None) for d in u))
    n=0
    with open(out+'_sheet.txt','w',encoding='utf-8') as f:
        for d in u:
            if st[d]['rc']!=1 and not st[d]['title']: continue
            n+=1; f.write(f"## {n} {d}\nREG: {st[d]['title']} || {st[d]['meta']}\n")
            for o in [o for o in o20 if o['doi'].lower()==d]:
                f.write(f"  [{o['occurrence_id']} {o['question']} {o['link_certainty']}] LIST:{o['list_title'][:200]} <<{o['text_before'][-230:]} @@ {o['text_after'][:170]}>>\n")
    print('sheet',n)
