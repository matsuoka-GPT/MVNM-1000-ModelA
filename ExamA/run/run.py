from trial import *
import row_secondary,lifecycle
from concurrent.futures import ProcessPoolExecutor
def out(name,rows):
 rows=list(rows)
 with open('step6e_rev3D4_'+name+'.csv','w',encoding='utf-8-sig',newline='') as f:
  w=csv.DictWriter(f,list(dict.fromkeys(k for r in rows for k in r)));w.writeheader();w.writerows(rows)
def pos(s):return {(x['instrument_id'],x['holder'],x['issuer']):int(x['opening_yen']) for x in s['financial']}
def file(n,m):return Path("confirmed" if not n.startswith("C0") or n.endswith("off") else "runs")/n/f"{m}.gz"
def get(n,m):return json.loads(gzip.decompress(file(n,m).read_bytes()))
def run(n):
 k,c=n[:2],n[2:4]
 first,last=(0,3) if 'early' in n else (65 if 'resume' in n else 64,67)
 z=source();a=verified(z,c,first)
 if 'resume' in n:a=get(n[:4],first)
 assert sim.digest(a['state'])==a['state_sha256']
 assert not row_secondary.enabled and lifecycle.mode=='B0'
 if k!='C0' or (E/'sovereign.py').exists():
  import sovereign as sov
  sov.mode=k
 file(n,first).parent.mkdir(parents=True,exist_ok=False)
 save(file(n,first),dict(state=a['state'],state_sha256=a['state_sha256']))
 for m in range(first+1,last+1):
  row_secondary.trace.clear()
  b=step(a['state'],m)
  if k=='C0' or n.endswith(('resume','repeat','off')):
   other=verified(z,c,m) if k=='C0' else get(n[:4],m)
   for j in ('state','tables','state_sha256'):assert raw(b[j])==raw(other[j]),(n,m,j)
  if k in ('C2','C4'):sov.check(b['state']['bonds'],pos(b['state']))
  save(file(n,m),b)
  print(n,m,b['validation']['integrated_gdp_yen'],flush=True)
  a=b
  if -Ledger(b['state']).b['BANK','equity:net_worth']<=0:break
if __name__=='__main__':
 with ProcessPoolExecutor(5) as p:
  for batch in sys.argv[1:]:
   list(p.map(run,batch.split(',')))
