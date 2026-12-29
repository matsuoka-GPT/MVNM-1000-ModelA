import numpy as np
B=4666007
def split(n,w):
 if not n:return w*0
 assert 0<n<=sum(w)
 p=w*n;q=p//sum(w);q[np.argsort(-(p%sum(w)),kind='stable')[:int(n-sum(q))]]+=1
 assert sum(q)==n and np.all(q<=w)
 return q
def start(a):
 global due,old,limit
 old=a.get('claim5',a['n']*0)
 limit=B+int(a.get('carry5',[0])[0])
 due=a['n']*0
def decide(a,d,preview):
 global due
 # Counterfactual without a current award, after actual debt service.
 income=preview['n4_actual']-d['aid5']
 debt=d['principal']+d['credit_principal']
 assets=a['cash']+a['demand']+a['term']
 gap=np.maximum(0,a['life']-assets-np.maximum(0,income-debt)-d['aid5'])
 a['test5']=income.copy()
 a['streak5']=np.where(income<a['life'],a.get('streak5',0)+1,0)
 gap=np.where((a['house']==0)|(a.get('pending6',a['n']*0)>0),gap,0)
 due=split(min(limit,int(sum(gap))),gap)
def parts(tx):
 sums={k:sum(int(t['amount_yen']) for t in tx if t.get('reference_tx_id')=='R01017' and t['settlement']==k) for k in ('cash','arrears_payment','accrual')}
 paid=split(sums['cash'],due);past=split(sums['arrears_payment'],old)
 assert sum(due-paid)==sums['accrual']
 assert not sum(paid) or sum(old-past)==0
 return paid,past
def book(a,d,tx):
 paid,past=parts(tx)
 d['due5']=due.copy();d['aid5']=paid+past;d['past5']=past
 a['claim5']=old-past+due-paid
 a['carry5']=np.array([limit-sum(due)],dtype=np.int64)
def resolve(adv,a,m,micro,out):
 import copy,sync6,simulate
 start(micro.A)
 snap=copy.deepcopy((micro.A,micro.prior,micro.templates))
 sync6.resolve(adv,a,m,micro,out)
 simulate.TABLES.clear()
 decide(snap[0],micro.D,micro.A)
 micro.A,micro.prior,micro.templates=snap
 return sync6.resolve(adv,a,m,micro,out)
