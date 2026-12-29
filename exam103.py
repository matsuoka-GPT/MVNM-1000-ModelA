from collections import Counter
from testT import *
from observe5 import obs
import numpy as np,sys
seed=int(sys.argv[1]);assert 42<=seed<=46;c='N7final_'+str(seed);oFile='exam'+str(seed)
prev=a=None;rows=[];carry=claim=0;extra=[];end={}
for m in range(1,int(sys.argv[2])+1):
 if len(sys.argv)>3:
  import time
  while not (path(c)/f'{m:02}.watch').is_file():
   if 'Traceback' in P('logs',c+'0.log').read_text(errors='ignore'):raise RuntimeError(m)
   time.sleep(3)
 j=snap(c,m);t=j['engine']['tables'];d=j['d'];b=j['a'];e=j.get('capital6',{}).get('events',[])
 if a:
  if any(x['legacy'] for x in e):
   h=next(x for x in j['engine']['state']['life']['groups'] if x['borrower']=='HH' and x['lender']=='BANK')
   assert h['scheduled']==h['prior_due']+(h['opening']-h['prior_due'])//max(1,h['maturity']-m+1)
  for x in e:
   i=x['idx'];assert a['house'][i]==x['house'] and a['bank'][i]==x['legacy']
   a['demand'][i]+=x['paid']
   a['life'][i]=b['life'][i]
   assert not b['owner'][i] and x['house']+x['loss']==x['legacy']+x['mortgage']+x['paid']
  changes=Counter()
  for x in j.get('capital6',{}).get('journal',[]):
   changes[x['sector'],x['account']]+=x['debit_yen']-x['credit_yen']
  for x in t['monthly_balance_sheets']:
   sect=x['sector'];side=x['side'];k=(sect,side+':'+x['item'])
   assert int(x['amount_yen'])==end.get(k,0)+changes[k]*(-1 if side in ('liability','equity') else 1),(m,k)
  for k,v in changes.items():
   sect,key=k;side,item=key.split(':',1)
   r=next(x for x in t['monthly_balance_sheets'] if (x['sector'],x['side'],x['item'])==(sect,side,item))
   assert int(r['amount_yen'])==end[k]+v*(-1 if side in ('liability','equity') else 1)
  assert t['credit_bank'][0]['bank_equity_yen']==end['BANK','equity:net_worth']-sum(x['loss'] for x in e)
 end={(x['sector'],x['side']+':'+x['item']):x['closing_yen'] for x in t['monthly_balance_sheets']}
 prev,a,r=check(c,m,prev,a);rows.append(r)
 f=next(x for x in t['fiscal_government_funding'] if x['template_id']=='R01017')
 due=sum(d['due5']);paid=sum(d['aid5']);carry+=4666007-due
 assert 0<=carry==b['carry5'][0] and due==f['benefit_entitlement_yen']
 assert claim==f['opening_arrears_yen'] and paid==f['benefit_cash_yen']+f['prior_arrears_repaid_yen']
 claim+=due-paid
 assert claim==sum(b['claim5'])==f['closing_arrears_yen']
 ids={x['tx_id'] for x in t['transaction_results'] if x['reference_tx_id']=='R01017'}
 for sector,acct in [('G','government_deposit'),('HH','bank_transaction_deposit')]:
  assert sum((x['credit_yen']-x['debit_yen'])*(1 if sector=='G' else -1) for x in t['journal'] if x['tx_id'] in ids and x['sector']==sector and acct in x['account'])==paid
 if m==1:
  life=np.array(b['life']);assert len(life)==450 and sum(b['n'])==1000 and np.all(life>=b['base7'])
  remaining=np.zeros_like(life);series=np.zeros_like(life);leases=set()
 for event in e:
  if event['house']:leases.add(event['idx']);life[event['idx']]=b['base7'][event['idx']]+b['rate7'][event['idx']]
 assert np.array_equal(life,b['life']) and leases==set(np.flatnonzero(b['rent7']))
 assert sha(path(c)/f'{m:02}.gz')==json.loads((path(c)/f'{m:02}.watch').read_bytes())['gz']
 v=np.array(b['rent7']);new=np.array(d['rent_new7']);past=np.array(d.get('rent_old7',v*0))
 assert np.array_equal(v,new+d.get('rent_paid7',v*0)) and np.all(remaining>=past)
 remaining+=new-past
 assert np.array_equal(remaining,j['prior'].get('hhdue_LEASE7_BANK',v*0))
 series=(series+1)*(np.array(d['gap'])>0)
 assert np.array_equal(series,b['short'])
 assert min(b['cash']+b['demand']+b['term'])>=0
 assert min(x['closing_units'] for x in t['inventory_rollforward'])>=0
 assert all(x['new_demand_units']==x['realized_sales_units']+x['supply_unfilled_units']+x['funding_unfilled_units'] for x in t['demand_diagnostics'])
 extra.append(dict(m=m,due=due,paid=paid,carry=carry,claim=claim,events=len(e),**{k:sum(x[k] for x in e) for k in ('house','legacy','mortgage','loss')},proceeds=sum(x['paid'] for x in e),pending=sum(b.get('pending6',[]))))
 tx=t['transaction_results'];cr=t['credit_bank'][0]
 rent=sum(b['rent7']);cash=sum(d.get('rent_paid7',[]));old=sum(d.get('rent_old7',[]));unpaid=sum(d['rent_new7'])
 key='hhdue_LEASE7_BANK'
 assert rent==cash+unpaid
 assert all(not v or (v==b['rate7'][i] and not b['owner'][i] and b['life'][i]==v+b['base7'][i]) for i,v in enumerate(b['rent7']))
 arrears=sum(j['prior'].get(key,[]))
 assert arrears==(extra[-2]['rent_due'] if m>1 else 0)+unpaid-old
 renttx=[x for x in tx if x['reference_tx_id']=='LEASE7']
 assert all(x['payer']=='HH' and x['recipient']=='BANK' for x in renttx)
 assert sum(x['amount_yen'] for x in renttx if x['settlement']=='arrears_payment')==old
 memo=sum(x['amount_yen'] for x in tx if x['reference_tx_id']=='R00630')
 f3=sum(x['reference_units'] for x in tx if x['io_cell']=='Y/F3/private_consumption/domestic_month_yen')
 assert f3==sum(x['realized_sales_units'] for x in t['demand_diagnostics'] if x['industry']=='F3' and x['use']=='private_consumption'),(m,f3)
 assert memo>=0 and all(x['amount_yen']==x['reference_units'] for x in tx if x['reference_tx_id']=='R00630')
 assert not any(x['net_worth_residual_yen'] for x in t['institutional_income_saving'])
 assert sum(x['closing_asset_yen'] for x in t['financial_counterparts'] if x['instrument_id']==key and x['holder']=='BANK' and x['issuer']=='HH')==arrears
 assert sum(b['n4_ref'])==sum(b['n4_actual']) if m==1 else b['n4_ref']==anchor
 if m==1:anchor=b['n4_ref'];assert min(anchor)>0
 assert cr['bank_equity_yen']+cr['bank_equity_change_yen']==cr['closing_bank_equity_yen']
 assert min(b['term'])>=0 and min(b['demand'])>=0

 assert sum(x['reference_units'] for x in renttx if x['settlement']!='arrears_payment')==rent
 ids={x['tx_id'] for x in renttx}
 def leg(p,k):return sum(x['debit_yen']-x['credit_yen'] for x in t['journal'] if x['tx_id'] in ids and x['sector']==p and x['account']==k)
 assert leg('HH','financial_asset:bank_transaction_deposit / BANK')==-cash-old
 assert leg('BANK','liability:bank_transaction_deposit / HH')==cash+old
 assert leg('BANK','equity:net_worth')==-rent and leg('HH','equity:net_worth')==rent
 assert leg('BANK','financial_asset:'+key+' / HH')==unpaid-old
 assert leg('HH','liability:'+key+' / BANK')==old-unpaid
 assert cr['credit_capacity_yen']==min(cr['capital_limit_yen'],cr['liquidity_limit_yen'])
 assert cr['closing_bank_equity_yen']==end['BANK','equity:net_worth']
 assert sum(b['house'])==end['HH','nonfinancial_asset:housing']
 o=obs(j,'off_'+str(seed),m)
 bank=next(y for y in t['institutional_income_saving'] if y['sector']=='BANK')
 housing=next(y for y in t['monthly_balance_sheets'] if y['sector']=='BANK' and y['item']=='housing')
 h=extra[-1];h.update(receivers=sum(v>0 for v in d['aid5']),income=sum(b['n4_actual']),liquid=sum(b['cash']+b['demand']+b['term']),redeem=sum(d['term_release']),essential=sum(d['essential']),optional=sum(d['optional']),streak=max(b['short']),leases=sum(x>0 for x in b['rent7']),rent=rent,rent_cash=cash,rent_old=old,rent_new=unpaid,rent_due=arrears,after_gap=sum(v for i,v in enumerate(d['gap']) if b['rent7'][i]),housing=housing['closing_yen'],dep=-housing['transaction_change_yen'],profit=bank['net_saving_yen'],loans=cr['executed_yen']+cr['hh_draw'],constrained=int(cr['approved_yen']<cr['applied_yen']))
 for k in 'gap poor gdp real hh_nom hh_real employed tax social fiscal cpi investment gov_cash'.split()+['F%d_%s'%(i,k) for i in range(7) for k in ('sales','surplus')]:h[k]=o[k]
 for k in 'closing_bank_equity_yen closing_reserves_yen credit_capacity_yen liquidity_limit_yen capital_limit_yen'.split():h[k]=cr[k]
 for s in ('G','HH','NFC','CB','BANK','NPISH','OFI','ROW'):
  for side in ['financial_asset','liability']:h[s+'_'+side]=sum(y['closing_yen'] for y in t['monthly_balance_sheets'] if y['sector']==s and y['side']==side)
 h.update(memo=memo,liquidCash=sum(b['cash']),ordDeposit=sum(b['demand']),term=sum(b['term']),reorder=sum(d['reorder']),poorAfter=sum(1 for i,v in enumerate(d['gap']) if v and b['rent7'][i]))
 h['bonds']=sum(y['closing_yen'] for y in t['monthly_balance_sheets'] if y['sector']=='G' and y['side']=='liability' and y['item'].split(' / ')[0] in ('jgb','treasury_bills','local_bonds'))
 h['G_due']=sum(y['carry_yen'.replace(chr(8203),'')] for y in j['engine']['state']['arrears'] if y['debtor']=='G')
 assert int(housing['amount_yen'])==h['housing']+h['dep']
 assert sum(b['n4_actual'])==sum(sum(d[k]) for k in 'benefits other internal_wage salary_recovered n4_business wage'.split())-sum(sum(d[k]) for k in 'bank_interest ofi_interest credit_interest_cash credit_interest_recovery transfer n4_old tax social'.split())
 assert cr['executed_yen']+cr['hh_draw']<=cr['credit_capacity_yen']
 h.update(new_claim=f['new_arrears_yen'],prior_aid=f['prior_arrears_repaid_yen'],bankRisk=cr['at_risk_principal_yen'],life=sum(b['life']),wish=sum(d['wish']),duration3=sum(x>=3 for x in b['short']),duration12=sum(x>=12 for x in b['short']))
 write(oFile+'-monthly.csv',extra)
 print(m,rent,cash,unpaid,old,arrears,flush=True)
write(oFile+'.csv',rows);write(oFile+'-monthly.csv',extra)
