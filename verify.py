"""Run from a fresh checkout. No downloads and no checkpoint imports."""
import argparse,csv,hashlib,os,sys,subprocess,shutil
from pathlib import Path as P
os.chdir(P(__file__).resolve().parent)
if not __debug__:raise RuntimeError('Do not use -O')
def digest(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read(p):
 with open(p,encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def run(cwd,*args):
 subprocess.run([sys.executable,'-B',*args],cwd=cwd,check=True,env=dict(os.environ,PYTHONUTF8='1',OPENBLAS_NUM_THREADS='1'))
parser=argparse.ArgumentParser()
parser.add_argument('workbook',type=P)
parser.add_argument('--mode',choices=['check','short','full','five'],default='check')
args=parser.parse_args()
for line in P('SOURCE.sha256').read_text().splitlines():
 sha,n=line.split('  ',1)
 assert digest(P(n))==sha,n
book=P('ExamA/run/engine/inputs/2024ss62_jp.xlsx')
for p in [args.workbook,book] if book.exists() else [args.workbook]:
 assert digest(p)=='beb078809faeb547647d66eaef23c985f3b550a779a90558bf466f531dce15e6'
if not book.exists():shutil.copyfile(args.workbook,book)
if args.mode=='check':sys.exit(0)
a=P('ExamA');valid=a/'run/valid';valid.mkdir();(a/'results').mkdir()
run('.','check101.py')
run(a,'initial.py')
run(a,'short101.py')
for f,num in [('boundaries.csv',21),('ExamA/tests.csv',84),('ExamA/extra.csv',1),('ExamA/newtests.csv',16)]:
 rows=read(f);assert len(rows)==num and all(x['passed']=='1' for x in rows),f
tag='R6_X2_Z4_V2_D2_S1_R2_G2_B1_C4'
def compare():
 rows=read('A42.csv');assert len(rows)==252
 for r in rows:
  i=int(r['m'])
  if i<=12:assert digest(valid/(tag+'_short')/f'{i:02}.gz')==r['sha256'],i
  if args.mode!='short':assert digest(valid/tag/f'{i:02}.gz')==r['sha256'],i
if args.mode!='short':run(a,'replay101.py')
compare()
if args.mode=='five':
 for i in range(43,47):
  run(a/'run','rev_run.py','252',str(i),tag+'_A'+str(i),'0','6','../J1.json','../R2.json','../K1.json','../C4.json','house23.json')

run('.','limits102.py')
from audit102 import audit
import gzip,json
for i in (range(42,47) if args.mode=='five' else [42]):
 prev=None
 folder=valid/(tag+('_A'+str(i) if i!=42 else '')+('_short' if args.mode=='short' else ''))
 for m in range(1,13 if args.mode=='short' else 253):
  prev=audit(json.load(gzip.open(folder/('%02d.gz'%m))),m,prev)
print('PASS',args.mode)
