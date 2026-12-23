from ledger_h import *
from functools import lru_cache
cfg=json.loads(Path('settings_r.json').read_bytes())
M=master()
def col(k):return np.array([r[k] for r in M])
minor=col('n')==col('child')
thresholds=[1,1000000,3000000,5000000,10000000]
def band(x):return np.searchsorted(thresholds,x,side='right')
def financial(a):return a['cash']+a['demand']+a['term']
def refine(x,rng,tail):
 y=x.copy()
 for j in range(1,6):
  ix=np.where(band(x)==j)[0];n=len(ix)
  if not n:continue
  ix=rng.permutation(ix);lo=thresholds[j-1]
  if j<5:y[ix]=lo+((2*np.arange(n)+1)*(thresholds[j]-lo))//(2*n)
  else:
   w=(np.arange(n)+.5)/n
   if tail=='exponential':w=-np.log1p(-w)
   y[ix]=lo+alloc(total(x)-total(y)+total(y[ix])-lo*n,np.rint(w*1e9))
 assert total(x)==total(y) and np.array_equal(band(x),band(y))
 return y
def costs(a):
 n=a['n'];g=n>1;o=a['owner'];ch=col('child');c=np.array(cfg['costs'])
 amount=np.zeros((7,len(n)),dtype='int64')
 for j in [0,1]:
  mask=g==j
  for k in range(7):
   if not c[j,k]:continue
   if k==1:w=~o
   elif k==2:w=o
   elif k==6:w=ch
   else:
    delta=(c[1,k]-c[0,k])/(cfg['size']-1)
    w=np.rint(c[0,k]+delta*(n-1))
   amount[k]=amount[k]+alloc(c[j,k]*int(sum(mask)),w*mask)
 return amount
def split(x,cap,w):
 # solve capped proportional margins then integer remainder
 z=np.zeros_like(x);active=x>0
 while cap:
  ix=np.where(active)[0];d=alloc(cap,w[ix]);full=d>=x[ix]
  if not full.any():z[ix]=d;break
  ii=ix[full];z[ii]=x[ii];cap-=total(x[ii]);active[ii]=False
 return z
def prepare(seed,case,tail):
 a=build(seed);n=a['n'];x=financial(a)
 if case in (1,5):x=refine(x,np.random.default_rng(seed+100000),tail)
 if case in (3,5):
  # Same aggregate cash, buffer demand proportional to sqrt of holding (scenario)
  cash=split(x,total(a['cash']),np.rint(np.sqrt(x)*1000))
  ratio=np.full(len(n),total(a['demand'])/total(a['term']))
  sel=(n==1)&(col('old')==1)
  odds=cfg['odds'];ratio[sel]=(odds[1]+odds[3])/2
  weight=np.rint((x-cash)*ratio/(1+ratio)*1000)
 else:
  cash=alloc(total(a['cash']),x);weight=x-cash
 if case in (1,3,5):
  a['cash']=cash;a['demand']=split(x-cash,total(a['demand']),weight);a['term']=x-cash-a['demand']
 if case in (4,5):a['life']=alloc(total(a['life']),costs(a).sum(axis=0))
 return a
@lru_cache
def sources():
 t=json.load(gzip.open('H0/001.gz'))['tables'];h=sorted(t['household_income'],key=lambda r:r['household'])
 check_ids([r['household'] for r in h],[r['id'] for r in M])
 def v(k):return np.array([r.get(k,0) for r in h])
 late=alloc(564015,col('n'));w=v('wage_cash');tax=v('income_tax');soc=v('employee_social')
 other=v('cash_di_yen')-w-tax-soc-v('benefits')+alloc(971580,col('n'))+alloc(672207,col('n'))
 return dict(early=v('benefits')-late,late=late,wage=w,tax=tax,social=soc,other=other)
def settle(x,values,seq,retry):
 bal=x.copy();low=x.copy();arrears=np.zeros_like(x);paid=arrears.copy()
 for k in seq:
  v=values[k];tmp=bal+v
  arrears+=np.maximum(0,-tmp);bal=np.maximum(tmp,0)
  if retry:
   p=np.minimum(arrears,bal);paid+=p;bal-=p;arrears-=p
  low=np.minimum(bal,low)
 assert np.array_equal(bal-arrears,x+sum(values.values()))
 return dict(low=low,missed=arrears+paid,repaid=paid,end_due=arrears,end_cash=bal,gap=np.maximum(arrears-bal,0))
def simulate(seed=cfg['seeds'][0],case=5,tail=cfg['tail']):
 a=prepare(seed,case,tail);s=sources().copy()
 s.update(interest=-alloc(971580,a['bank'])-alloc(672207,a['ofi']),principal=-alloc(4857899,a['bank']),life=-a['life'])
 x=a['cash']+a['demand']
 paths=[]
 for i,seq in enumerate(['early life wage tax social interest late other principal','early late wage other tax social life interest principal','life interest principal tax social early wage late other','early life wage tax social interest late other principal']):
  paths.append(settle(x,s,seq.split(),i==3))
 return a,s,paths
