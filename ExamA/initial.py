from pathlib import Path
from collections import Counter
import sys,csv,hashlib,subprocess,os,runpy,json,concurrent.futures
sha=lambda b:hashlib.sha256(b).hexdigest()
def get(i):
 os.chdir('run');sys.path.insert(0,os.getcwd());name='R6_X2_Z4_V2_D2_S1_R2_G2_B1_C4_pre'+str(i)
 sys.argv=['rev_run.py','0',str(i),name,'0','6','../J1.json','../R2.json','../K1.json','../C4.json','house23.json']
 q=runpy.run_path('rev_run.py')
 a=q['micro'].A;st=q['a']['state'];r=Path('valid',name,'population.csv').read_bytes()
 rows=list(csv.DictReader(r.decode('utf-8-sig').splitlines()));roles=Counter(u['role'] for u in rows)
 assert len(set(x['person'] for x in rows))==1000 and len(set(x['new'] for x in rows))==450
 assert (roles['employee'],roles['other_employed'],roles['unemployed'])==(456,45,18)
 bs=Counter();ac=Counter();net=Counter()
 for x in st['balance_sheet']:
  s,d,k,v=x['sector'],x['side'],x['item'],int(x['amount_yen'])
  bs[s,d,k]+=v;net[s]+=v if d.endswith('_asset') else -v
 for x in st['financial']:
  p,h,j,v=x['instrument_id'],x['holder'],x['issuer'],int(x['opening_yen'])
  ac[h,'financial_asset',p+(' / '+j if j else ' / issuerless')]+=v
  if j:ac[j,'liability',p+' / '+h]+=v
 assert not any(net.values()),net
 ob=Counter({k:v for k,v in bs.items() if k[1] in ('financial_asset','liability')})
 assert ac==ob,(ac-ob,ob-ac)
 totals={k:int(a[k].sum()) for k in 'cash demand term firm house bank ofi life owner'.split()}
 for k,p in q['micro'].mapping.items():
  assert totals[p]+(totals['firm'] if p=='demand' else 0)==bs['HH','liability' if p in ['bank','ofi'] else 'nonfinancial_asset' if p=='house' else 'financial_asset',k]
 assert q['policy']['rev5']=='Y3' and q['policy']['stage_x']==2 and q['sync6'].enabled
 packed=json.dumps(dict(a={k:v.tolist() for k,v in a.items()},engine=q['a'],policy=q['policy'],rank=q['micro'].rank.tolist()),ensure_ascii=False,allow_nan=False).encode()
 Path('valid',name,'opening.json.gz').write_bytes(__import__('gzip').compress(packed,mtime=0))
 print(json.dumps(dict(opening_sha=sha(packed),seed=i,asset_seed=int(a['seed'][0]),people=len(rows),households=len(a['n']),**roles,**totals,pop_sha=sha(r),state_sha=q['a']['state_sha256'],household_sha=q['micro'].signature(a),order_sha=sha(q['micro'].rank.tobytes()),bs_residual=0,pairs_residual=0)))
def pre(i):
 def init():return subprocess.check_output([sys.executable,'-B','initial.py',str(i)]).splitlines()[-1]
 a=init();assert a==init()
 return json.loads(a)
if __name__=='__main__':
 if len(sys.argv)>1:get(int(sys.argv[1]))
 else:
  with concurrent.futures.ThreadPoolExecutor(5) as ex:rows=list(ex.map(pre,range(42,47)))
  assert len({r['state_sha'] for r in rows})==len({r['pop_sha'] for r in rows})==1
  with open('results/initial.csv','w',newline='') as f:
   w=csv.DictWriter(f,rows[0]);w.writeheader();w.writerows(rows)


