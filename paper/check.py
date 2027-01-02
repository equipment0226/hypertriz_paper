"""Run at the repository root with python3 -B paper/check.py. No network or models."""
from pathlib import Path
from tempfile import TemporaryDirectory
from collections import Counter
import csv,sys,tarfile,hashlib,shutil,subprocess,os,json
if not __debug__:raise RuntimeError("Run without -O")
p=Path(__file__).resolve().parent
root=p.parent
r=root/'evaluations'/'RAILWAY-STAGES'
def read(f):return list(csv.DictReader(f.open(encoding='utf-8-sig')))
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
for line in (r/'SHA256SUMS').read_text().splitlines():
 h,f=line.split(maxsplit=1);assert sha(r/f)==h,f
for line in (p/'SHA256SUMS').read_text().splitlines():
 h,f=line.split(maxsplit=1);assert sha(p/f)==h,f
print('Archive and paper checksums OK',flush=True)
with TemporaryDirectory()as w:
 d=Path(w);st=d/'extracted';V=d/'work';X=V/'funnel';C=V/'curves';K=V/'crosswalk'
 shutil.copytree(p/'scripts',V);X.mkdir();K.mkdir();st.mkdir()
 shutil.copytree(r/'results',V/'stage');shutil.copy(r/'pairs.csv',K)
 for n in ('input_hashes','resource_review'):shutil.copy(p/'inputs'/(n+'.csv'),X)
 for n in ('parents','human'):shutil.copy(p/'inputs'/(n+'.csv'),K)
 for archive in sorted(r.glob('Q-???.tar.xz')):
  with tarfile.open(archive)as t:
   for m in t:
    assert (m.isfile()or m.isdir()) and (st/m.name).resolve().is_relative_to(st)
    t.extract(m,st,filter='data')
 def run(k,*args):
  print(k,flush=True)
  with (V/(k+'.json')).open('wb')as out:subprocess.run([sys.executable,'-B',str(V/(k+'.py')),*map(str,args)],stdout=out,check=True,env=dict(os.environ,PYTHONHASHSEED='0'))
 run('plan_R5',root);run('architecture_R5_1',root,st);run('modules_R5_1',root,st,X)
 run('origins_R5_1',st,X,root/'total evalset.xlsx');run('contradictions_R5_1',st,X)
 run('operational_pairs_R5_1',st,X);run('depth_path_R5_1',root,st,X)
 run('funnel_R5_1',root,X);run('curves_R5_1',C);run('coverage_R5',K)
 for folder in ['funnel','curves']:
  for f in sorted((p/folder).glob('*.csv')):
   assert read(f)==read(V/folder/f.name),f.name
 q=read(p/'questions.csv');qs=[x for x in q if x['population']=='regular20']
 assert len(q)==21 and len(qs)==20
 XQ={x['q']:x for x in read(X/'source_counts.csv')}
 for x in qs:
  assert all(x[k]==XQ[x['q']][k]for k in 'raw N D_reach D_only I_reach I_only Xcheck_only new_only'.split())
  h=[z for z in read(K/'human.csv')if z['question']==x['q']]
  b=[z for z in read(K/'parents.csv')if z['question']==x['q']]
  assert len(h)==int(x['human'])and len(b)==int(x['N'])
  assert sum(bool(z['child_id']) for z in b)==int(x['report'])
  assert sum(int(z['first_page']) for z in b)==int(x['first'])
  assert sum(z['status']=='채택'and int(z['broad_hits'])>0 for z in h)==int(x['covered'])
 assert [sum(int(x[k]) for x in qs)for k in 'raw N D_only I_only report adopted covered first'.split()]==[43273,1644,425,309,1565,129,85,60]
 print('OK: 20 regular cases, 1 illustration. 43273 -> 1644; adopted matches 85/129.')
