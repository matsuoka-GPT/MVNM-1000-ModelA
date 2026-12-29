from start import *
import argparse
for stream in (sys.stdout, sys.stderr):
 if hasattr(stream,"reconfigure"):stream.reconfigure(encoding="utf-8")
os.chdir(P(__file__).resolve().parent)
if not __debug__:raise RuntimeError('assertions required')
ap=argparse.ArgumentParser()
ap.add_argument('workbook',type=P)
ap.add_argument('--months',type=int,choices=[0,12,252],default=0)
ap.add_argument('--seeds',type=int,nargs='+',choices=range(42,47),default=[42])
args=ap.parse_args()
os.environ.update(NEED_MODE='N2',MV_B4='off',PYTHONUTF8='1',OPENBLAS_NUM_THREADS='1')
for line in P('SOURCE.sha256').read_text().splitlines():
 digest,n=line.split('  ',1);assert sha(n)==digest,n
book=run/'engine/inputs/2024ss62_jp.xlsx'
assert sha(args.workbook)=='beb078809faeb547647d66eaef23c985f3b550a779a90558bf466f531dce15e6'
if not book.exists():shutil.copyfile(args.workbook,book)
assert sha(book)==sha(args.workbook)
print("Inputs verified",flush=True)
if not args.months:sys.exit()
from checkpoint import check, CONTENT, CheckpointError
import platform,zlib,importlib.metadata as md
expected={(int(x['seed']),int(x['month'])):x['sha256'] for x in read('baseline/states.csv')}
payload={(int(x['seed']),int(x['month'])):(x['content_sha256'],int(x['bytes'])) for x in read('baseline/content.csv')}
assert set(payload)==set(expected)=={(i,m) for i in range(42,47) for m in range(1,253)}
print(platform.system(),platform.release(),platform.machine(),sys.version,'zlib',zlib.ZLIB_RUNTIME_VERSION)
for name in ('numpy','openpyxl','et_xmlfile'):print(name,md.version(name))
for p in [run/'valid',P('ExamA/results'),P('logs')]:p.mkdir(exist_ok=True)
for i in args.seeds:
 c='N7final_'+str(i);m=args.months
 assert not path(c).exists() and not path(c+'_resume').exists()
 launch(c,m,mode='off')
 result=[]
 for month in range(1,m+1):
  p=path(c)/f'{month:02}.gz'
  ref=expected[i,month]
  try:
   status,wrapper,digest,values=check(p,ref,*payload[i,month])
  except CheckpointError as exc:
   raise SystemExit(str(exc))
  checks={k:n for k,n in values.items() if 'residual' in k}
  assert len(checks)>=5 and not any(checks.values()),(month,checks)
  if status==CONTENT:
   print(f'{i}/{month} {status}: gzip expected={ref} actual={wrapper} content={digest}',flush=True)
  result.append(dict(seed=i,month=month,sha256=wrapper,reference_gzip=ref,content_sha256=digest,status=status,**checks))
 launch(c,m,m-1,'off')
 # Same host and same settings must still replay byte-for-byte.
 assert sha(path(c)/f'{m:02}.gz')==sha(path(c+'_resume')/f'{m:02}.gz'), 'restart mismatch'
 subprocess.run([sys.executable,'-B','exam103.py',str(i),str(m)],check=True)
 assert read('exam%d-monthly.csv'%i)==read('baseline/%d.csv'%i)[:m], 'monthly series mismatch'
 write(f'residuals{i}.csv',result)
 print('verified',i,m, CONTENT if any(x['status']==CONTENT for x in result) else result[0]['status'])
