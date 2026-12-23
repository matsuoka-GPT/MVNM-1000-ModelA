from run23 import *
import hashlib,csv
from collections import Counter
def write(f,rr):
 if not rr:return
 with open(f+'.csv','w',encoding='utf-8-sig',newline='') as g:
  w=csv.DictWriter(g,dict.fromkeys(k for x in rr for k in x));w.writeheader();w.writerows(rr)
def S(rows,k):return sum(x[k] for x in rows)
def audit(case,p,N,wait=False):
 history=[];checks=[];months=[];ages=[];last=None;prev={};debts={};seen=set()
 handle=gzip.open(case+'_loans.csv.gz','wt',encoding='utf-8-sig',newline='')
 writer=None
 for m in range(1,N+1):
  file=p/f'{m:02}.gz'
  if wait:
   while not file.with_suffix('.watch').exists():
    log=P(p.name+'.log').read_text(errors='replace')
    if 'Traceback' in log or 'research_end' in log:raise RuntimeError(m)
    time.sleep(4)
  h=hashlib.sha256(file.read_bytes()).hexdigest()
  assert h==json.loads(file.with_suffix('.watch').read_bytes())['gz']
  if case=='M0':assert h==rows('../V23/L1checks.csv')[m-1]['sha']
  q=get(p,m);a=q['a'];d=q['d'];e=q['engine'];t=e['tables'];x=e['housing'];b=t['credit_bank'][0];tx=t['transaction_results']
  assert not any(v for k,v in e['validation'].items() if 'residual' in k)
  assert len(tx)==len(set(r['tx_id'] for r in tx))
  v=t['state_continuity'][0]
  if last:assert last==v['opening_sha256']
  last=v['closing_sha256']
  j=Counter();mov=Counter()
  for r in t['journal']:
   n=r['debit_yen']-r['credit_yen'];j[r['sector'],r['tx_id']]+=n;mov[r['sector'],r['account']]+=n
  assert not any(j.values())
  stock=Counter();finance=0;liab=0
  for r in t['monthly_balance_sheets']:
   k=r['sector'];s=r['side'];amt=r['closing_yen'];i=r['item']
   assert amt-int(r['amount_yen'])==mov[k,s+':'+i]*(-1 if s in ('equity','liability') else 1)
   if k=='HH':
    stock[i]=amt
    if s=='financial_asset':finance+=amt
    if s=='liability':liab+=amt
  assert all(z['closing_liability_yen'] in (None,z['closing_asset_yen']) for z in t['financial_counterparts'])
  assert all(z['row_residual_yen']==0 for z in t['transaction_flow_matrix'])
  assert all(z['fixed_capital_residual_yen']==0 for z in t['productive_fixed_capital'])
  assert all(not(z['net_worth_residual_yen'] or z['finance_residual_yen']) for z in t['institutional_income_saving'])
  g=t['integrated_gdp'][0];lm=t['labor_market'][0]
  assert g['income_yen']==g['production_yen']==g['expenditure_yen'] and g['real_production_yen']==g['real_expenditure_yen']
  assert lm['population']==1000 and lm['households']==len(a['id'])==450
  jobs=x.get('jobs',[]);loans=x['schedule']
  assert b['executed_yen']+b['hh_approved']<=b['credit_capacity_yen']
  cap=sum(r['amount_yen'] for r in tx if r['item']=='housing_investment' and r['payer']=='HH')
  repair=sum(r['amount_yen'] for r in tx if r['item']=='major_repair')
  retired=sum(d.get('retire23',[]));dep=sum(d['house_cfc']);house=sum(a['house'])
  if m==1:opening=3078946340
  assert opening+cap-dep-retired==house==stock['housing'] and stock['land']==5377961142
  assert sum(d['housing'])+sum(d['memo_house'])==cap
  if case!='L0':
   assert sum(a['owner'])==348 and sum(a['scale23'])==3078946340
   assert len({r['id'] for r in jobs})==len(jobs)
   assert S(jobs,'capital')==cap and S(jobs,'repair')==repair and S(jobs,'draw')==x['draw']
   assert S(jobs,'paid')==cap+repair and S(jobs,'retired')==retired
   assert S(jobs,'approved')==x['approved'] and S(jobs,'application')==x['application']
   for r in jobs:
    i=r['idx'];key=r['project']
    assert a['owner'][i] and a['id'][i]==r['id'] and r['left']==r['remaining']+r['units']
    assert 0<=r['approved']<=r['eligible']<=r['application']
    if case!='M0':
     assert 0<=r['draw']<=r['approved']+r['reserved'] and r['draw']*5<=r['price']*4
     assert r['end_limit']==r['reserved']+r['approved']-r['released']-r['draw']
     assert not r['draw'] or (r['closed'] and r['received']==r['draw'] and r['loan'])
     assert not r['start'] or r['application']==r.get('ask25',0)
     if r['booked']:
      assert r['candidate'] and r['ready']
      assert r['advance']==(0 if r['route']=='self' else r['price']-r['need'])
     else:assert not r['advance']
     assert r['offset']==min(r['opening26']+r['advance'],r['paid'])
     assert r['end_advance']==(0 if r['stop'] else r['opening26']+r['advance']-r['offset'])
     assert not r['stop'] or (r['review'] and r['loss']==r['old_claim']+r['paid'] and r['refund']==r['price']-r['reserved'])
     if r['end_start']:assert a['price24'][i]==r['price'] and r['end_limit']<=r['price'] or r['route']=='self'
     if r['closed']:assert not r['remaining'] and not r['end_limit'] and not r['end_advance']
     if r['booked'] or r['start']:
      assert r['old_claim']+r['paid']==r['price']*(r['size']-r['remaining'])//r['size']
    else:assert (key not in seen)==bool(r['new'])
    seen.add(key)
    if key in prev:assert prev[key]==r['left']
    prev[key]=r['remaining']
    if r['status']=='complete':assert a['since23'][i]==0 and (r['kind']==1 or a['age23'][i]==0)
    else:assert a['age23'][i]==r['age']+1
    history.append(dict(m=m,**r))
   for i,o in enumerate(a['owner']):
    if o:ages.append(dict(m=m,id=a['id'][i],age=a['age23'][i],since=a['since23'][i],scale=a['scale23'][i],stock=a['house'][i],wip=a['work23'][i]))
   assert len(loans)==len({r['loan_id'] for r in loans})
   for r in loans:
    tag=r['loan_id'];old,interest=debts.get(tag,(0,0))
    assert old+r['draw_yen']-r['principal_paid_yen']==r['principal_yen']>=r['delinquent_principal_yen']>=0
    assert interest+r['interest_due_yen']-r['interest_paid_yen']-r['prior_interest_paid_yen']==r['unpaid_interest_yen']
    assert a['id'][r['idx']]==r['owner_id']
    debts[tag]=r['principal_yen'],r['unpaid_interest_yen']
    if not writer:
     writer=csv.DictWriter(handle,['m']+list(r));writer.writeheader()
    writer.writerow(dict(m=m,**r))
   assert S(loans,'principal_yen')==stock['loans_6d5 / BANK'] and S(loans,'unpaid_interest_yen')==stock['interest_receivable_6d5 / BANK']
   assert S(loans,'draw_yen')==x['draw']
   for k,col in [('draw','draw_yen'),('principal','principal_paid_yen'),('interest_cash','interest_paid_yen'),('interest_recovery','prior_interest_paid_yen')]:
    assert S(loans,col)==sum(r['amount_yen'] for r in tx if r['settlement']=='credit_'+k and 'HH' in (r['payer'],r['recipient']))
  if case!='M0':
   for i,locked in enumerate(d['encumbered24']):
    # Reorders have their own post-obligation ceiling. Check the initial allocation independently.
    late=max(0,d['reorder'][i]-d['pre_gap'][i])
    if locked and d['optional'][i]>late:
     assert d['essential'][i]+d['optional'][i]-d['reorder'][i]<=d['opening'][i]-locked,(m,i)
   assert x['end24']==sum(a['reserve24']) and x['open24']==(months[-1]['end24'] if months else 0)
   assert x['free24']==max(0,x['limit']-x['open24']) and x['approved']+x['nfc']<=x['free24']
   assert x['draw']+x['nfc']<=x['limit']
   ext=[r for r in jobs if r['route']=='external']
   prior=months[-1]['claim24'] if months else 0
   claim=prior+S(ext,'paid')-S(ext,'offset')-S(ext,'received')-S(ext,'waiver')
   assert claim==stock['construction_due / NFC']==sum(max(0,a['spent23'][i]-a['price24'][i]+a['reserve24'][i])+a['debt24'][i] for i in range(450) if not a['route24'][i]),(m,claim,stock)
   receipts=[r for r in x['returns26'] if r['route']=='external']
   assert S(ext,'end_advance')==stock['construction_advance / NFC']
   assert sum(d['deposit26'])==S(jobs,'advance')
   assert S(ext,'advance')==sum(t['amount_yen'] for t in tx if t['item']=='prepayment26')
   assert S(ext,'offset')==sum(t.get('offset26',0) for t in tx)
   assert S(receipts,'balance')==stock['construction_refund / NFC']==(months[-1]['refund_balance'] if months else 0)+S(ext,'refund')-S(receipts,'paid')
   assert S(ext,'loss')==sum(t['amount_yen'] for t in tx if t['item']=='capital_transfer26')
   assert S(ext,'received')==sum(r['amount_yen'] for r in tx if r['item']=='construction_collection')
   assert S(ext,'paid')==sum(r['amount_yen'] for r in tx if r.get('arrears_instrument')=='construction_due' and r['settlement']=='accrual')
   for r in loans:
    if r['issued_month']==m:assert r['interest_due_yen']==r['principal_due_yen']==0
  opening=house
  checks.append(dict(case=case,m=m,sha=h,sfc=0,tfm=0,bs=0,financial=0,capital=0,gdp=0,real=0,continuity=0,house=0,loans=0))
  y=dict(case=case,m=m,initial=S(jobs,'initial'),merged=S(jobs,'merged'),capital=cap,repair=repair,gross=cap+repair,retired=retired,cfc=dep,house=house,land=stock['land'],wip=sum(a.get('work23',[])),maintenance=sum(d['maintenance_bill']),own_used=S(jobs,'own_used') if jobs else sum(d['housing'])+sum(d['builder_paid']),principal=S(loans,'principal_yen'),repay=S(loans,'principal_paid_yen'),interest=S(loans,'interest_paid_yen'),recovered=S(loans,'prior_interest_paid_yen'),late=S(loans,'delinquent_principal_yen'),unpaid=S(loans,'unpaid_interest_yen'),risk=b['at_risk_principal_yen'],jobs=lm['employed'],hh_assets=finance,hh_liabilities=liab,gdp=g['production_yen'],real=g['real_production_yen'],cons=t['nominal_real_gdp'][0]['nominal_consumption_yen'],gap=sum(i>0 for i in d['gap']),gap_yen=sum(d['gap']),corporate=b['executed_yen'],bank_equity=b['closing_bank_equity_yen'],bank_saving=next(z['net_saving_yen'] for z in t['institutional_income_saving'] if z['sector']=='BANK'),room=b['capital_limit_yen'],liquid=b['liquidity_limit_yen'],limit=b['credit_capacity_yen'])
  for k in ['application','eligible','approved','draw']:
   y[k]=x[k];y[k+'_count']=sum(z[k]>0 for z in jobs)
  for i,n in [(1,'repair'),(2,'rebuild')]:
   sub=[r for r in jobs if r['kind']==i];y[n+'_new']=S(sub,'new')-S(sub,'initial')
   for z in ['complete','building','paused','deferred']:y[n+'_'+z]=sum(r['status']==z for r in sub)
  for f in t['industry_production']:
   code=f['industry'];y[code+'_output']=f['output'];y[code+'_demand']=f['final_demand']
   y[code+'_employees']=sum(r['industry']==code and r['employment_state']=='employee' for r in t['employment_people'])
  for gov in (True,False):
   y['gov_interest' if gov else 'private_interest']=sum(r['posted_cash_yen'] for r in tx if r['recipient']=='BANK' and (r['payer']=='G' if gov else r['payer'] in ['HH','NFC','NPISH','OFI']) and ('interest' in r['item'] or r.get('reference_tx_id')=='R01026-I1' and r['item']=='household_recovery'))
  y['private_interest']+=sum(r['amount_yen'] for r in tx if r['recipient']=='BANK' and (r['item']=='legacy_interest_recovery' or r['item']=='household_recovery' and r.get('reference_tx_id')=='R01026-I1'))
  y['qualified_nfc']=S(t['credit_demand'],'borrower_cap_yen')
  y['compete']=min(y['qualified_nfc'],y['limit'])-y['corporate']
  def f2(k):return next(i for i in t[k] if i.get('industry')=='F2')
  costs=f2('production_costs');work=f2('credit_demand')
  assert work['purpose']=='working'
  y.update(capacity=f2('productive_fixed_capital')['fixed_capacity_units'],cash=f2('industry_liquidity')['closing_yen'],
   sales=costs['nominal_sales_yen'],cost=costs['production_cost_yen'],profit=costs['net_operating_and_mixed_yen'],
   nfc_invest=sum(z['gfcf_yen'] for z in t['equipment_deliveries'] if z['owner']=='NFC'))
  for k in ['operating_reserve_yen','applied_yen','borrower_cap_yen','approved_yen','executed_yen','reason','ordinary_draw','ocf_proxy_yen']:
   y['F2_'+k]=work[k]
  for side in ('financial_asset','liability','equity'):
   y['NFC_'+side]=sum(z['closing_yen'] for z in t['monthly_balance_sheets'] if z['sector']=='NFC' and z['side']==side)
  for k in ('principal_paid_yen','interest_paid_yen','delinquent_principal_yen','principal_yen','unpaid_interest_yen'):
   y['working_'+k]=sum(z[k] for z in t['credit_debt_service'] if z['industry']=='F2' and z['purpose']=='working')
  ext=[r for r in jobs if r['route']=='external']
  y['earned']=S(ext,'paid');y['collected']=S(ext,'received') if case!='M0' else y['earned']
  units=S(ext,'units')
  y['estimated_cost']=round(costs['production_cost_yen']*units/max(1,costs['output_units']))
  y['estimated_profit']=y['earned']-y['estimated_cost']
  y['claim24']=claim if case!='M0' else 0
  y['started']=sum(r['units']>0 and r['left']==r.get('size',r['left']) and not r.get('start') for r in jobs) if case!='M0' else sum(r['paid']>0 and r['wip']==r['capital'] for r in jobs)
  if case!='M0':
   for k in 'space24 open24 free24 end24 release24 quoted24 work24 required24'.split():y[k]=x[k]
   for k in 'candidate booked stop end_due end_advance'.split():y[k]=S(jobs,k)
   y['handover_wait']=sum(r['status']=='handover_wait' for r in jobs)
   y['contracts']=sum(r['price'] for r in jobs if r['booked'])
  y.update(prepayment=S(ext,'advance'),offset=S(ext,'offset'),advance_balance=S(ext,'end_advance'),loss=S(ext,'loss'),waiver=S(ext,'waiver'),refund=S(ext,'refund'),returned=S(receipts,'paid'),refund_balance=S(receipts,'balance'),advance_internal=S(jobs,'advance')-S(ext,'advance'),builder_stops=S(jobs,'stop'),credit_receipts=S(ext,'offset')+S(ext,'received')-S(ext,'loss')+S(ext,'waiver'),add_ask=sum(r.get('ask25',0) for r in jobs),add_draw=sum(r.get('add25',0) for r in jobs))
  y['collected']+=y['prepayment']
  months.append(y)
  if m%12==0:print(case,m,flush=True)
 handle.close()
 for tail,data in [('checks',checks),('monthly',months),('projects',history),('age',ages)]:write(case+tail,data)
if __name__=='__main__':
 tag=sys.argv[1]
 audit(tag,P('../V23')/path(4) if tag=='M0' else path(4,'_short' if tag=='short' else ''),12 if tag=='short' else 252,tag=='O1')
