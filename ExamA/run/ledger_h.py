"""Immutable month-zero satellite. No writes into economic state."""
import json,csv,hashlib,gzip,math
from pathlib import Path
import numpy as np
from collections import Counter,defaultdict
from fractions import Fraction
def read(p):
 with open(p,encoding='utf-8-sig',newline='') as fp:return list(csv.DictReader(fp))
def dump(p,rows):
 rows=list(rows)
 with open(p+'.csv','w',encoding='utf-8-sig',newline='') as fp:
  w=csv.DictWriter(fp,list(rows[0]));w.writeheader();w.writerows(rows)
def digest(b):return hashlib.sha256(b).hexdigest()
def total(x):return sum(map(int,x))
def alloc(amount,w):
 w=list(map(int,w));den=sum(w)
 if amount<0 or not w or min(w)<0 or den<=0:raise ValueError('weights')
 q,r=zip(*(divmod(amount*v,den) for v in w));u=list(q)
 for j in sorted(range(len(u)),key=lambda j:-r[j])[:amount-sum(q)]:u[j]+=1
 assert sum(u)==amount
 return np.array(u,dtype=np.int64)
def rate(a,b):return int(a)/int(b) if b>0 else ''
def check_ids(ids,expected):
 if len(set(ids))!=len(ids) or list(ids)!=list(expected):raise ValueError('IDs')
def liquid_transfer(col,j,amount):
 if j<0 or j>=len(col) or int(col[j])+amount<0 or int(col[j])+amount>2**63-1:raise ValueError('balance')
 col[j]=int(col[j])+amount
def master():
 people=read('L252_initial_people.csv')
 assert len(set(x['person'] for x in people))==len(people)
 hh=defaultdict(Counter)
 for x in people:hh[x['household']].update(['members',x['age_group'],x['initial_role']])
 anchor=json.loads(Path('anchor.json').read_bytes())
 check_ids(sorted(hh),sorted(anchor))
 return [dict(id=k,n=v['members'],child=v['0–14'],adult=v['15–64'],old=v['65+'],workers=v['employee']+v['other_employed'],unemployed=v['unemployed'],m2=anchor[k]) for k,v in sorted(hh.items())]
def account_rows():
 return [x for x in read('L252_initial_bs.csv') if x['sector']=='HH' and x['side']!='equity']
mapping={'currency / CB':'cash','bank_transaction_deposit / BANK':'demand','bank_time_deposit / BANK':'term','housing':'house','loans / BANK':'bank','loans / OFI':'ofi'}
def code(r):
 k=mapping.get(r['item'],'')
 return k if (k in ['bank','ofi'])==(r['side']=='liability') else ''
def grouped(total_n,p,rng):
 return np.repeat(np.arange(len(p)),alloc(total_n,p))
def build(seed=None):
 c=json.loads(Path('h.json').read_text());seed=c['seed'] if seed is None else seed
 rng=np.random.Generator(np.random.PCG64(seed))
 M=master();N=len(M)
 def col(k):return np.array([v[k] for v in M],dtype=np.int64)
 size=col('n');income=col('m2');single=size==1
 senior=(col('old')>0)&(col('adult')==0)
 q=np.zeros(N,dtype=int);own=np.zeros(N,dtype=bool)
 for a in [True,False]:
  ix=np.where(single==a)[0];ix=ix[np.lexsort((rng.random(len(ix)),income[ix]))]
  q[ix]=np.arange(len(ix))*5//len(ix)
  score=np.array(c['q_home'])[q[ix]] if not a else np.where(senior[ix],798,450)
  # Weighted sampling without replacement, conditional on tenure margins.
  rank=rng.exponential(size=len(ix))*(1000-score)/score
  rank[col('child')[ix]==size[ix]]=np.inf
  own[ix[np.argsort(rank)[:round(len(ix)*c['owner'][int(not a)]/1000)]]]=True
 fac=np.where(single,0,1)
 def proxy(k,name):
  mean=np.array(c['means'][k])[fac]
  return np.where(single,mean,np.array(c[name])[q])
 def synth(key,weight,mean):
  levels=grouped(N,c[key],rng)
  high=(sum(map(int,mean))-sum(c['bins'][j] for j in levels if j<5))/sum(levels==5)
  assert high>=1000
  # Stratified ranks; condition large debt on ownership without labelling purpose.
  ix=np.argsort(rng.exponential(size=N)/weight,kind='stable')[::-1]
  if key=='loans':
   minor=col('child')[ix]==size[ix]
   ix=np.r_[ix[minor],ix[~minor]]
   top=ix[own[ix]][-sum(levels==5):]
   ix=np.r_[ix[~np.isin(ix,top)],top]
  w=np.zeros(N,dtype=np.int64)
  w[ix]=np.array(c['bins']+[round(high)],dtype=np.int64)[levels]*10000
  return w
 sav=synth('savings',proxy(0,'q_save')*np.where(senior,1.35,1),np.array(c['means'][0])[fac])
 debt=synth('loans',proxy(1,'q_debt')*np.where(senior,0.38,1),np.array(c['means'][1])[fac])
 # Partition the principal across counterparties by random contract order.
 rows=account_rows();amount={code(r):int(r['amount_yen']) for r in rows if code(r)}
 d=alloc(amount['bank']+amount['ofi'],debt);bank=np.zeros_like(d);rem=amount['bank']
 for j in rng.permutation(N):
  bank[j]=min(rem,d[j]);rem-=int(bank[j])
 assert rem==0
 a=dict(id=np.array([x['id'] for x in M]),n=size,income=income,quintile=q+1,owner=own,bank=bank,ofi=d-bank,raw_debt=debt,raw_saving=sav)
 for k in ['cash','demand','term']:a[k]=alloc(amount[k],sav)
 target=np.array(c['means'][2])[fac]*10000
 raw_house=np.zeros(N,dtype=np.int64)
 for g in (0,1):
  group=fac==g
  raw_house+=alloc(total(target[group]),group*own*size)
 a['house']=alloc(amount['house'],raw_house);a['raw_house']=raw_house
 a['life']=alloc(c['month_life'],size)
 a['unallocated']=np.array([0 if code(r) else int(r['amount_yen']) for r in rows],dtype=np.int64)
 a['seed']=np.array([seed])
 return a
def signature(a):
 h=hashlib.sha256(Path('h.json').read_bytes())
 for k,v in sorted(a.items()):h.update(str((k,v.shape,v.dtype.str)).encode()+v.tobytes())
 return h.hexdigest()
def save(a,path):
 np.savez(path,**a)
 return signature(a)
def load(path,sig,ids):
 with np.load(path,allow_pickle=False) as z:a=dict(z)
 check_ids(a['id'],ids)
 if signature(a)!=sig:raise ValueError('state or settings')
 return a
