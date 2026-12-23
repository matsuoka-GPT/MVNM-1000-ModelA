from rate_run import *
import recycle,labor_policy as lp
def config(n):
 i=int(n[1]);g,p,x=[i in z for z in ((1,4,5,7),(2,4,6,7),(3,5,6,7))]
 return dict(government=g,private=p,external=x,bank_loan_annual_rate='0.02' if 'R2' in n else '0.01',external_investment_recirculation_rate='0.5' if 'Z50' in n else '0' if 'Z0' in n or not x else '1',fixed='old' not in n)
cases=['I'+str(i) for i in range(8)]
more7=['I7-R2-Z100','I7-R1-Z50','I7-R2-Z50','I7-R1-Z0','I7old']
def guard(a,sig,start):
 if a['signature']!=sig or a['m']!=start or sim.digest(a['state'])!=a['state_sha256']:raise ValueError('incompatible checkpoint')
def run7(args):
 n,start,end=args
 base='E3' if n in ('repeat','resume') else n
 c=json.loads(Path('settingsE.json').read_bytes())[base]
 if c['private']:
  select('L2' if c['bank_loan_annual_rate']=='0.02' else 'L01')
  fr.MODE['bank_loan_annual_rate']=c['bank_loan_annual_rate']
 else:
  configure('FIN_BASE');probe.prevent=False;lifecycle.mode='B0';renew.mode=0
 if c['government']:sv.mode='C4';sv.split=True;sv.rate=100
 sv.joint=sum(c[k] for k in ('government','private','external'))>=2
 row_secondary.exclude_equity=True
 if c['external']:row_secondary.enabled=row_secondary.noncash=True;row_secondary.manage=3
 recycle.rate=recycle.parse(c)
 if c['fixed']:lp.fixed_di=json.loads(Path('anchor.json').read_bytes())
 folder='long/'+n
 Path(folder).mkdir(exist_ok=True,parents=True)
 a=load(path('archive/L01',0) if not start else path('long/'+base,start))
 sig=sha(raw([c,lp.fixed_di]))
 if start:guard(a,sig,start)
 else:save(path(folder,0),dict(state=a['state'],state_sha256=a['state_sha256'],signature=sig,m=0))
 for m in range(start+1,end+1):
  assert sim.digest(a['state'])==a['state_sha256']
  probe.log.clear();row_secondary.trace.clear();sv.events.clear();recycle.report.clear()
  row_secondary.previous=a.get('plan',{}).get('current',0)
  try:b=step(a['state'],m)
  except Exception as err:
   import traceback
   Path(folder,'stop.json').write_bytes(raw(dict(month=m,before=a['state_sha256'],failure=traceback.format_exc(),events=sv.events,payments=row_secondary.trace,allocation=recycle.report)))
   raise
  st=b['state']
  if c['government']:sv.check(st['bonds'],pos(st))
  b.update(m=m,signature=sig,events=list(sv.events),payments=list(row_secondary.trace),allocation=list(recycle.report),plan=row_secondary.report)
  if n!=base:assert raw(b)==raw(load(path('long/'+base,m)))
  for r in st['financial']:assert r['closing_liability_yen'] in (None,r['closing_asset_yen'])
  if 'life' in st:lifecycle.reconcile(st['life']['groups'],pos(st))
  if m<=prefix[base] and base!='E4':
   assert raw(b)==raw(load(path('runs7/'+names[int(base[1])],m)))
  save(path(folder,m),b)
  print(n,m,b['validation']['integrated_gdp_yen'],flush=True)
  assert -Ledger(st).b['BANK','equity:net_worth']>0
  a=b

names='I0 I7-R1-Z0 I7-R1-Z50 I7 I7-R2-Z0 I7-R2-Z50 I7-R2-Z100'.split()
prefix={'E'+str(i):12 if i in (0,3) else 3 for i in range(7)}
def launch(job):
 import traceback
 try:run7(job)
 except Exception as e:
  d=Path('long',job[0]);d.mkdir(exist_ok=True,parents=True)
  log={'trace':traceback.format_exc()}
  for frame,_ in traceback.walk_tb(e.__traceback__):
   for k in ('m','t','r','tx','credit_decisions','debt_service','cash','desk_g','book','funding','a'):
    if k in frame.f_locals:
     v=frame.f_locals[k]
     if k=='a' and isinstance(v,dict):v=v.get('state_sha256')
     if k=='desk_g':v=getattr(v,'log',None)
     log[k]=v
  (d/'failure.json').write_text(json.dumps(log,default=str,ensure_ascii=False))
  print(job,str(e)[:120],flush=True);return False
 return True
def batch(jobs):
 with ProcessPoolExecutor(7,max_tasks_per_child=1) as pool:return all(list(pool.map(launch,jobs)))
if __name__=='__main__':
 assert batch([(n,0,k) for n,k in prefix.items()])
 Path('regression.json').write_bytes(raw({n:[sha(raw(load(path('long/'+n,m)))) for m in range(1,k+1)] for n,k in prefix.items()}))
 batch([(n,k,120) for n,k in prefix.items()])
