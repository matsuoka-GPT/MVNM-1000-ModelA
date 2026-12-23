"""Only committed month ends. Interest perimeter is the existing combined basket."""
from pathlib import Path
import json,hashlib
from collections import Counter
def classify(prev,m,p,i,temp=False,stop=True):
 if prev and (prev['m']+1!=m or prev['end']):raise ValueError('duplicate, skipped or terminal month')
 if min(p,i)<0:raise ValueError('negative')
 streak=(prev['streak'] if prev else 0)+1 if p or i else 0
 state='red' if streak>=2 else 'yellow' if streak else 'warning' if temp else 'normal'
 return dict(m=m,principal_close=p,basket_interest_close=i,streak=streak,state=state,end=bool(stop and streak>=2))
def observe(prev,m,e,stop=True):
 t=e['tables'];s=e['state'];b=s['bonds'];h=b['history'][-1];tx=t['transaction_results']
 assert h['month']==m and e['validation']['month']==m
 assert not any(v for k,v in e['validation'].items() if 'residual' in k)
 pos=Counter()
 for r in t['financial_counterparts']:
  assert r['closing_liability_yen'] in (None,r['closing_asset_yen'])
  if r['instrument_id']=='jgb' and r['holder']!='G':pos[r['holder']]+=r['closing_asset_yen']
 book=Counter();old=0;p=0
 for r in b['groups']:
  book[r['holder']]+=r['principal']
  if r['maturity']<m:old+=r['paid']
  if r['maturity']<=m:p+=r['principal']
 assert pos==book and p==h['due']-h['redeemed']
 assert sum(r['amount_yen'] for r in tx if r['item']=='jgb_redemption')==h['redeemed']
 op=prev['principal_close'] if prev else 0
 oi=prev['basket_interest_close'] if prev else 0
 assert 0<=old<=op<=h['due']
 due=sum(r['interest'] for r in b['interest']);paid=sum(r['paid'] for r in b['interest'])
 keys={'payable:R%05d'%j for j in range(1032,1039)}
 def debt(r):return r['debtor']=='G' and r['instrument'] in keys
 i=sum(r['carry_yen'] for r in s['arrears'] if debt(r))
 claims=[r for r in tx if r['payer']=='G' and r['item']=='government_interest']
 assert all('payable:'+r['reference_tx_id'] in keys or r.get('arrears_instrument') in keys for r in claims)
 assert paid==sum(r['amount_yen'] for r in claims if r['settlement']=='cash')
 recovered=sum(r['amount_yen'] for r in tx if r['payer']=='G' and r['settlement']=='arrears_payment' and r.get('arrears_instrument') in keys)
 assert i==oi+due-paid-recovered
 gap=sum(r['amount_yen'] for r in tx if r['payer']=='G' and r['settlement']=='accrual' and r['item']!='government_interest')
 unpaid=sum(r['carry_yen'] for r in s['arrears'] if r['debtor']=='G')-i
 temp=bool(gap or due>paid or p or any(r.get('payer')=='G' for r in t['constraint_events']))
 z=classify(prev,m,p,i,temp and not unpaid,stop)
 return z|dict(open_principal=op,due_including_old=h['due'],principal_paid=h['redeemed'],old_principal_paid=old,open_interest=oi,basket_due=due,basket_paid_current=paid,interest_collection=recovered,old_interest_paid_max=min(oi,recovered),old_interest_paid_min=max(0,recovered-(due-paid)),other_accrual=gap,other_unpaid=unpaid,in_month_gap=int(temp),cleared=int(temp and not(p or i or unpaid)),reason='two consecutive month ends: JGB principal or combined government interest' if z['end'] else '')
def restore(path,start,stop):
 if not start:return None
 z=json.loads(path.with_suffix('.watch').read_bytes())
 assert z['m']==start and z['stop_enabled']==stop and not z['end'] and z['gz']==hashlib.sha256(path.read_bytes()).hexdigest()
 return z
def commit(path,z,stop):
 assert path.is_file()
 data=z|dict(stop_enabled=stop,gz=hashlib.sha256(path.read_bytes()).hexdigest())
 tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(data,sort_keys=True),encoding='ascii')
 tmp.replace(path.with_suffix('.watch'))
 return z['end']
