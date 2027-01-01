import json,glob,os,re
def load(root):
    """yield (file, agent, [events]) ; event=(ts,kind,data)"""
    for f in [os.path.join(root,'main.jsonl')]+sorted(glob.glob(root+'/subagents/**/agent-*.jsonl',recursive=True)):
        ev=[]
        for l in open(f,encoding='utf-8',errors='replace'):
            try: d=json.loads(l)
            except: continue
            if d.get('type') not in('user','assistant') or 'message' not in d: continue
            m=d['message']; c=m.get('content')
            if isinstance(c,str): c=[{'type':'text','text':c}]
            ev.append((d.get('timestamp'),d['type'],m,c,d))
        yield f,('main' if f.endswith('main.jsonl') else os.path.basename(f)[6:-6]),ev
def rtext(b):
    c=b.get('content'); return c if isinstance(c,str) else ''.join(x.get('text','') for x in (c or []) if isinstance(x,dict))
