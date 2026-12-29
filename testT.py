from precheck import *
def check(c,m,prev,a):
 j=snap(c,m);t=j['engine']['tables'];d=j['d'];b=j['a']
 prev=audit(j,m,prev,factors=factors('off'))
 v=d['term_release'];n=sum(v)
 if a:
  assert v==[min(u,max(0,l-x-y)) for u,l,x,y in zip(*(a[k] for k in ('term','life','cash','demand')))]
  assert b['term']==[x-y for x,y in zip(a['term'],v)]
 lines=[x for x in t['journal'] if x['tx_id']=='IR_term']
 assert len(lines)==(4 if n else 0)
 for sector in ['HH','BANK']:
  for word,sign in [('time_deposit',-1),('transaction_deposit',1)]:
   assert sum(x['debit_yen']-x['credit_yen'] for x in lines if x['sector']==sector and word in x['account'])==n*sign*(1 if sector=='HH' else -1)
 assert min(b['term'])>=0 and all(x==0 for k,x in j['engine']['validation'].items() if 'residual' in k)
 assert sum(b['term'])==next(x['closing_yen'] for x in t['monthly_balance_sheets'] if x['sector']=='HH' and x['item']=='bank_time_deposit / BANK')
 return prev,b,dict(seed=c[-2:],m=m,release=n,users=sum(u>0 for u in v),term=sum(b['term']),poor=sum(g>0 for g in d['gap']),gap=sum(d['gap']),gdp=t['integrated_gdp'][0]['production_yen'],real=t['integrated_gdp'][0]['real_production_yen'],cons=t['monthly_macro'][0]['private_consumption'],sha=sha(path(c)/f'{m:02}.gz'))
