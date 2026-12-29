import csv,sys,gzip,json,os,hashlib
from pathlib import Path as P
from fractions import Fraction
from collections import Counter
base=P('ExamA/run/engine/inputs')
def read(n):return csv.DictReader(open(base/n,encoding='utf-8-sig'))
basis={r['sector']:int(r['month_output_yen']) for r in read('step6a_industry_baseline.csv')}
tax=json.load(open('taxbase.json'))
def audit(j,m,prev,mode='P2',factors=None):
 e=j['engine'];t=e['tables'];tx=t['transaction_results']
 output={r['industry']:r['output'] for r in t['industry_production']}
 D={}
 for r in tax:
  i=r['buying_industry'];n=int(r['amount_yen'])*output[i]//basis[i]
  if r['item']=='domestic_vat':n=round(n*Fraction(e['state']['price_signals'][i]['index']))
  if factors and r['item']=='domestic_vat':n=round(n*factors[i])
  D[r['tx_id']]=n
 agg=Counter();pair={};new=Counter()
 for r in tx:
  k=r['reference_tx_id'];s=r['settlement'];n=r['amount_yen']
  if r['item']!='external_property_income_reinvested':agg[k,s]+=n
  if s in ('accrual','arrears_payment'):
   inst=r.get('arrears_instrument') or 'payable:'+k
   if inst.startswith(('payable:','life_due_','hhdue_')):new[inst,r['recipient'],r['payer']]+=n if s=='accrual' else -n
 D.update({'R01025-I2':963598,'R01025-I3':47206,'R01025-I4':48182,'R00602':5365*agg['R00600','cash']//51317})
 for k,n in D.items():
  assert n==agg[k,'cash']+agg[k,'accrual'],(m,k,n,agg[k,'cash'],agg[k,'accrual'])
 for k,n,owed in [('R01021',16730432,mode!='P2'),('R01022',5242152,mode=='P1')]:
  assert 0<=agg[k,'cash']<=n and agg[k,'accrual']==(n-agg[k,'cash'] if owed else 0),(m,k)
 for r in t['financial_counterparts']:
  k=r['instrument_id'],r['holder'],r['issuer'];o=int(r['opening_yen']);y=r['closing_asset_yen']
  assert r['closing_liability_yen'] in (None,y)
  if k[0].startswith(('payable:','life_due_','hhdue_')):
   assert o+new.pop(k,0)==y and (prev is None or prev.get(k,0)==o),(m,k,o,y)
   pair[k]=y
 assert not any(new.values()) and not any(v for k,v in e['validation'].items() if 'residual' in k)
 for r in t['fiscal_corporate_tax']:assert r['tax_assessed_yen']==r['tax_paid_yen']+r['new_tax_arrears_yen']
 for r in t['fiscal_government_funding']:assert r['benefit_entitlement_yen']==r['benefit_cash_yen']+r['new_arrears_yen']
 for r in t['legacy_service']:assert r['interest']==r['paid_interest']+r['new_unpaid'] and r['prior_interest']+r['new_unpaid']==r['unpaid']+r['recovered']
 for k,p in [('home_service','HH'),('credit_debt_service','NFC')]:
  x=[r for r in t['financial_counterparts'] if r['instrument_id']=='interest_receivable_6d5' and r['issuer']==p]
  assert sum(r['closing_asset_yen']-int(r['opening_yen']) for r in x)==sum(r['interest_due_yen']-r['interest_paid_yen']-r['prior_interest_paid_yen'] for r in t[k] if 'interest_due_yen' in r)
 jointcheck(j)
 return pair
weights={r['industry']:int(r['cash_deposits_yen']) for r in read('step6b1_rev1_industry_initial_stocks.csv')}
def allocation(n):
 den=sum(weights.values())
 a={k:v*n//den for k,v in weights.items()}
 for k in sorted(weights,key=lambda k:(-(weights[k]*n%den),k))[:n-sum(a.values())]:a[k]+=1
 return a
def jointcheck(j):
 e=j['engine'];t=e['tables']
 a,b=[r for r in t['transaction_results'] if r.get('paired_yen')]
 assert (a['reference_tx_id'],b['reference_tx_id'])==('R01021','R01022')
 x=a['amount_yen'];y=b['amount_yen'];c=a['row_free'];f=a['free_before']
 assert y==5242152==a['paired_yen']==b['paired_yen'] and y<=x<=min(16730432,c+y)
 r,= [r for r in e['payments'] if r['ref']=='R01021' and r['mode']=='cash']
 assert c==r['opening']+r['term']+r['bills']+r['jgb'] and r['post']==c+y-x>=0
 assert r['paid']==x and r['miss']==16730432-x
 assert min(f.values())>=0
 for n in range(min(16730432,c+y),x-1,-1):
  u=allocation(n);v=allocation(y)
  assert all(f[k]+u[k]>=v[k] for k in weights)==(n==x)
 assert sum(f.values())+c==sum(f[k]+u[k]-v[k] for k in weights)+r['post']
 for z in t['industry_liquidity']:assert z['minimum_yen']>=0
 for z in t['financial_counterparts']:
  if z['instrument_id'].startswith('payable:R0102') and z['instrument_id'] in ['payable:R01021','payable:R01022']:
   assert z['closing_asset_yen']==z['closing_liability_yen']

