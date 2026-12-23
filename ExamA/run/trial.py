"""Run from an extracted rev3-A package. Python 3.11+, assertions required."""
import sys,json,gzip,csv,hashlib,zipfile,os
from pathlib import Path
if not __debug__: raise RuntimeError('Use standard Python without -O')
D=Path(__file__).resolve().parent
os.chdir(D)
E=D/'engine'
sys.path[:0]=[str(E),str(D/'runner')]
from run_long import check,digest,save,CASES,ENGINE_SHA
from run_fin_rev2 import configure,checked_step,Ledger,run_credit,UndefinedBankAction
sim=run_credit.sim
sha=lambda b:hashlib.sha256(b).hexdigest()
raw=lambda x:json.dumps(x,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode()
R1='26e326d54312c11f0701667f8e8cd2a07df31d60f2106dfb124e0b9216c31070'
R2='a6802d046771f2eafe4f060fa4f59fb8dbabbf8e960793f2d6bf08ece56d8a48'
def source():
 path=Path(os.environ.get('REV1','../step6e_rev1/MVNM1000_v1.0.0_step1-3C-6e_rev1.zip'))
 assert digest(path)==R1
 return zipfile.ZipFile(path)
def verified(z,c,m):
 b=z.read(f'{c}/months/{m:03}.json.gz')
 p=json.loads(gzip.decompress(b))
 setting=CASES[c][0]
 assert p['month']==m and p['setting']==setting and p['engine_sha256']==ENGINE_SHA
 assert p['config_sha256']==sha((configure(setting)+digest(E/'fiscal_rev1.json')).encode())
 assert sim.digest(p['state'])==p['state_sha256']
 return p
def step(state,m):
 sim.TABLES.clear()
 before=sha(raw(state))
 end=checked_step(state,'H1',m)
 t=dict(sim.TABLES)
 v=check(t,end,state,Ledger,sim,m)
 assert before==sha(raw(state))
 return dict(state=end,state_sha256=sim.digest(end),tables=t,validation=v)
def output(name,rows):
 with open('step6e_rev3A_'+name+'.csv','w',encoding='utf-8-sig',newline='') as f:
  w=csv.DictWriter(f,list(dict.fromkeys(k for r in rows for k in r)))
  w.writeheader();w.writerows(rows)
def control():
 rows=[]
 with source() as z:
  for name in z.namelist():
   if name.startswith(('engine/','runner/')) and not name.endswith('/'):assert digest(D/name)==sha(z.read(name)),name
  for c in CASES:
   state=verified(z,c,53)['state']
   for m in range(54,57):
    ref=verified(z,c,m)
    a=step(state,m)
    for k in a:
     if raw(a[k])!=raw(ref[k]):
      print(k,a[k]==ref[k],[j for j in a[k] if raw(a[k][j])!=raw(ref[k][j])] if isinstance(a[k],dict) else '')
      raise ValueError((c,m,k))
    miss=next(r for r in a['tables']['constraint_events'] if r['payer']=='ROW')
    print(c,m,miss,flush=True)
    rows.append(dict(case=c,month=m,setting=ref['setting'],source_state=ref['state_sha256'],actual_state=a['state_sha256'],ordered_tables_sha256=sha(raw(a['tables'])),tables=len(a['tables']),first=miss['reference_tx_id'],shortfall=miss['unmet_yen'],identical=True))
    state=a['state']
 output('baseline_reproduction',rows)
if __name__=='__main__':control()
