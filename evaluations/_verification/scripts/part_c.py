"""usage: part_c.py S prefix out.json. My ratings are keyed by the number in the reading sheet (sorted unique lower-case DOIs with a record)."""
import csv,json,sys,collections,re
sys.stdout.reconfigure(encoding='utf-8')
S,pre,out=sys.argv[1:4]; E=S+'/rp/evaluations/E-13/'
st=json.load(open(pre+'_status.json',encoding='utf-8'))
occ=[o for o in csv.DictReader(open(E+'doi_occurrences.csv',encoding='utf-8-sig'))]
o20=[o for o in occ if o['question']!='Q-018']; has=lambda d: st[d.lower()]['rc']==1 and st[d.lower()]['title'] is not None
u=sorted({o['doi'].lower() for o in o20}); rec=[d for d in u if has(d)]
A={4,6,7,8,9,11,13,14,15,16,17,18,19,20,22,23,24,26,27,29,203,206,220,221,225,231,237,247,248,249,250,251,252,254,256,259,260,264}
U={261}
mine={d:('A' if i in A else 'U' if i in U else 'B') for i,d in enumerate(rec,1)}
dec={}
for l in open(E+'decisions.tsv',encoding='utf-8'):
    a,i,n=l.rstrip('\n').split('|',2); dec[int(i)]=a
print('decision rows',len(dec),'of which in Q-018',sum(1 for o in occ if int(o['occurrence_id']) in dec and o['question']=='Q-018'))
byd=collections.defaultdict(list)
for o in o20: byd[o['doi'].lower()].append(o)
def agg(v):
    v=set(v); return 'none' if not v else v.pop() if len(v)==1 else '+'.join(sorted(v))
t1=collections.Counter(); t2=collections.Counter(); dis=[]
for d in rec:
    dd=agg(dec[int(o['occurrence_id'])] for o in byd[d] if int(o['occurrence_id']) in dec); cc=agg(o['class'] for o in byd[d])
    t1[mine[d],dd]+=1; t2[mine[d],cc]+=1
    if mine[d] not in cc.split('+') or '+' in cc or (dd!='none' and dd!=mine[d]): dis.append((rec.index(d)+1,d,mine[d],'decision',dd,'class',cc,[o['occurrence_id'] for o in byd[d]],st[d]['title'][:80]))
print('mine',collections.Counter(mine.values())); print('vs decisions.tsv',dict(t1)); print('vs class column',dict(t2))
for x in dis: print(x)
print('class x record (occurrences, 20 q):',collections.Counter((o['class'],has(o['doi'])) for o in o20)); print('class x record (unique):',collections.Counter((agg(o['class'] for o in byd[d]),has(d)) for d in u))
print('D rows',[(o['occurrence_id'],o['question'],o['doi'],o['printed_as']) for o in occ if o['class']=='D'])
json.dump(dict(unique=len(u),with_record=len(rec),without=len(u)-len(rec),mine=collections.Counter(mine.values()),vs_decisions={'|'.join(k):v for k,v in t1.items()},vs_class={'|'.join(k):v for k,v in t2.items()},ratings=mine,disagree=dis),open(out,'w',encoding='utf-8'),ensure_ascii=False,indent=1)
