"""Opening capital settlement between two monthly ledgers."""
import numpy as np
def bridge(a,s,m):
 from engine import Ledger
 a['pending6']=np.zeros_like(a['n'])
 if m<=3:return {}
 l=Ledger(s);credit=s['credit_state']
 g=next(t for t in s['life']['groups'] if t['borrower']=='HH' and t['lender']=='BANK')
 assert g['principal_yen']==sum(a['bank'])
 room=min(l.cash('BANK'),credit['last_capacity']['liquidity_limit_yen'])
 events=[];removed=0
 ready=(a['streak5']>=3)&(a['life']>a['cash']+a['term']+a['demand']+np.maximum(0,a['test5']))
 for i in map(int,np.flatnonzero(ready)):
  h=int(a['house'][i]);b=int(a['bank'][i])
  loans=[x for x in credit['homes'] if x['idx']==i and x['principal_yen']]
  u=sum(x['principal_yen'] for x in loans)
  if not h and not (b and a['overdue'][i]):continue
  paid=max(0,h-b-u);loss=max(0,b+u-h)
  if paid>room or a['work23'][i] or a['advance26'][i] or a['debt24'][i]:
   a['pending6'][i]=1;continue
  legs=l.cash_legs(dict(payer='BANK',recipient='HH',amount_yen=paid,instrument=''))
  assert legs['bank_transaction_deposit','HH','BANK']==paid and not legs['cb_reserves','BANK','CB']
  entries=[]
  for key,v in [('nonfinancial_asset:housing',h),('financial_asset:loans / HH',-b),('financial_asset:loans_6d5 / HH',-u),('liability:bank_transaction_deposit / HH',-paid),('equity:net_worth',loss)]:
   if v:entries.append(('BANK',key,v))
  for key,v in [('nonfinancial_asset:housing',-h),('liability:loans / BANK',b),('liability:loans_6d5 / BANK',u),('financial_asset:bank_transaction_deposit / BANK',paid),('equity:net_worth',-loss)]:
   if v:entries.append(('HH',key,v))
  l.post('N6-%d-%d'%(m,i),entries)
  events.append(dict(idx=i,house=h,legacy=b,mortgage=u,paid=paid,loss=loss))
  if h:
   a['rent7'][i]=a['rate7'][i]
   a['life'][i]=a['base7'][i]+a['rent7'][i]
  a['demand'][i]+=paid;room-=paid;removed+=b
  for k in ['bank','overdue','late','house','owner','age23','since23','kind23']:a[k][i]=0
  for loan in loans:loan.update(principal_yen=0,delinquent_principal_yen=0)
 if not events:return {}
 if removed:
  g['principal_yen']-=removed;g['cumulative']+=removed
  g['overdue']=int(sum(a['overdue']))
  g.update(anchor=min(m-1,g['maturity']-1),anchor_paid=g['cumulative']+g['overdue'])
  assert g['initial']-g['anchor_paid']==sum(a['bank']-a['overdue'])
  g['resolved6']=g.get('resolved6',0)+removed
 result=l.close()
 for r in result:
  r['amount_yen']=r['closing_yen']
  r['transaction_change_yen']=0
  for k in ['flow_ex_volume_yen','other_volume_yen']:r.pop(k,None)
 for r in l.claims:
  h,i,k=r['holder'],r['issuer'],r['instrument_id']
  val=l.b[h,'financial_asset:'+k+' / '+(i or 'issuerless')]
  r.update(opening_yen=val,closing_asset_yen=val,closing_liability_yen=val if i else None)
 assert sum(a['house'])==l.b['HH','nonfinancial_asset:housing']
 assert sum(a['bank'])==g['principal_yen']==l.b['BANK','financial_asset:loans / HH']
 s.update(balance_sheet=result,financial=l.claims)
 return dict(events=events,journal=l.rows)

