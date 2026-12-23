import csv,sys,pickle,json,hashlib
from pathlib import Path as P
from fractions import Fraction as F
def rows(p):return list(csv.DictReader(open(p,encoding='utf-8-sig')))
def save(p,x):
 with open(p,'w',encoding='utf-8-sig',newline='') as f:
  w=csv.DictWriter(f,x[0]);w.writeheader();w.writerows(x)
def validate(path):
 a=pickle.load(open(path+'/cache.bin','rb'))
 total=[0]*3;cash=gov=0
 for m,h,b,s,f,t,l,n,d in a:
  rec=[sum(x['recovered'] for x in l if x['borrower']==p) for p in ('HH','NFC')]+[sum(x['prior_interest_paid_yen'] for x in n)]
  tx=[0]*3;seen=set()
  for x in t:
   k=x['item']
   if k=='household_recovery' and x['reference_tx_id']=='R01026-I1':i=0
   elif k=='legacy_interest_recovery':i=1;assert x['reference_tx_id']=='R01025-I1'
   elif k=='credit_interest_recovery':i=2;assert x['reference_tx_id'] in {r['loan_id'] for r in n}
   else:continue
   assert x['tx_id'] not in seen and x['posted_cash_yen']==(x['amount_yen'] if i==2 else 0)
   seen.add(x['tx_id']);tx[i]+=x['amount_yen']
  assert tx==rec
  total=[u+v for u,v in zip(total,rec)]
  gov+=int(b['government_cash_in']);cash+=int(b['private_interest'])+sum(rec[:2])
 if path=='J0':
  assert total==[19454911,334595,1760385] and (gov,cash)==(2333179704,254134789)
  assert rows('J0/check.csv')==rows('../V21diag/check.csv')
 print(path,len(a),total,gov,cash)
 return a
if __name__=='__main__':validate('J0')

