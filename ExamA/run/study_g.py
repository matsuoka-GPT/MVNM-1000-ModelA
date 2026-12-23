import sys

from runE import *

import evidence as e,distribution2 as d,sys

exec(Path('analyse.py').read_text().split('cfg=dict(income')[0].replace('    k=key(r);assert', '''    if r['product']=='new_loans':continue
    k=key(r);assert''').replace(' volume={k:', ''' stock['loans','BANK']+=sum(r['opening_principal_yen'] for r in t.get('home_service',[]))
 volume={k:'''))

def nfc(t):

 return next(r for r in t['institutional_income_saving'] if r['sector']=='NFC')

def outcome(t):

 div=sum(x['amount_yen'] for x in t['transaction_results'] if x['item']=='corporate_dividends')

 return nfc(t)['net_saving_yen'],div

def weights(t):

 if '2' in d.mode:

  return {x['industry']:max(0,x['net_yen']) for x in t['industry_cashflow'] if x['flow']=='operating'}

 return {x['industry']:max(0,x['net_operating_and_mixed_yen']) for x in t['production_costs']}

def signature(c,mode):

 base=sha(raw([c,lp.fixed_di]))

 if not mode:return base
 if 'G' in mode:base=sha(raw([base]+[sha(Path('engine/'+p+'.py').read_bytes()) for p in ['activity','engine','credit_policy','financial_reconstruction','simulate','home_g','labor_policy']]+[sha(Path('study_g.py').read_bytes())]))

 if 'F' in mode:base=sha(raw([base,sha(Path('engine/beneficiary.py').read_bytes()),sha(Path('products_d.csv').read_bytes()),sha(Path('studyd.py').read_bytes())]))

 if 'X' in mode:

  assert 'FE' in mode

  base=sha(raw([base]+[sha(Path(p).read_bytes()) for p in ['engine/attribf.py','refs_f.csv','study_f.py']]))

 if 'E' in mode:base=sha(raw([base]+[sha(Path(p).read_bytes()) for p in ['engine/attribe.py','linked_d.csv','studye.py']]))

 if 'K' in mode:base=sha(raw([base,sha(Path('engine/npk.py').read_bytes())]))

 if 'I' in mode:base=sha(raw([base,sha(Path('engine/owner.py').read_bytes()),'0881a0905329a645688daee1037579f4e9cc8f47f5cbd4c99d5c86cdb4280fba']))

 return sha(raw([base,mode,sha(Path('engine/distribution2.py').read_bytes()),'Erev2']))

def experiment(job):

 n,q,start,end=job.split(':');start=int(start);end=int(end)

 c=json.loads(Path('settingsE.json').read_bytes())[n]

 if c['private']:

  select('L2' if c['bank_loan_annual_rate']=='0.02' else 'L01')

  fr.MODE['bank_loan_annual_rate']=c['bank_loan_annual_rate']

 else:

  configure('FIN_BASE');probe.prevent=False;lifecycle.mode='B0';renew.mode=0

 if c['government']:sv.mode='C4';sv.split=True;sv.rate=100

 sv.joint=sum(c[k] for k in ('government','private','external'))>=2

 row_secondary.exclude_equity=True

 if c['external']:row_secondary.enabled=row_secondary.noncash=True;row_secondary.manage=3

 recycle.rate=recycle.parse(c)

 if c['fixed']:lp.fixed_di=json.loads(Path('anchor.json').read_bytes())

 key=job.replace(':','_')

 a=e.get(n,start)

 guard(a,signature(c,''),start)

 import owner,npk

 d.mode=q.replace('0','')

 if 'F' in q:

  assert not start,'no old branch under F'

  import activity,beneficiary

  orig=activity.revised_plan

  import attribe

  def revised(rows,*flags):

   assert 'X' in q and 'E' in q
   return orig(__import__("copy").deepcopy(__import__("family12").plan()),*flags)

  activity.revised_plan=revised

 sig=signature(c,d.mode)

 if d.mode:

  a['signature']=sig

  if 'D' in q:

   h=dict(saved=0,profits=[],weights={'F'+str(i):0 for i in range(7)})

   if start:

    rows=[x for x in e.read('institutional_income_saving') if x['case']==n and x['sector']=='NFC' and int(x['month'])<=start]

    assert len(rows)==start

    h.update(saved=sum(int(x['net_saving_yen']) for x in rows),weights=weights(a['tables']))

    for j in range(max(1,start-11),start+1):

     h['profits'].append(sum(outcome(e.get(n,j)['tables'])))

   a['history2']=h

 rows=[];detail=[dict(kind='branch',job=key,m=start,original=signature(c,''),signature=sig,state_hash=a['state_sha256'],past=sha(raw(a.get('history2',{}))))];signals=[]

 def advance(a,m):

  guard(a,sig,m-1)

  d.history=a.get('history2',{})

  owner.trace.clear();d.log.clear()

  probe.log.clear();row_secondary.trace.clear();sv.events.clear();recycle.report.clear()

  row_secondary.previous=a.get('plan',{}).get('current',0)

  npk.active=npk.start(a,pos(a['state'])) if 'K' in q else None

  import home_g
  home_g.active=dict(month=m,rate='1/1200',test='T' in q) if 'G' in q else None
  b=step(a['state'],m)
  if home_g.active:
   b['housing']=home_g.active
   b['tables']['home_service']=home_g.active['schedule']

  if npk.active:

   b['np_real']=npk.close(npk.active,b['tables'],b['state'],quantity)

   b['decisionK']=npk.active

  b.update(m=m,signature=sig,events=list(sv.events),payments=list(row_secondary.trace),allocation=list(recycle.report),plan=row_secondary.report)

  if 'D' in q:

   s,v=outcome(b['tables']);h=d.history

   assert v==sum(r['paid'] for r in d.log if r['kind']=='dividend')<=max(0,h['saved'])

   b['history2']=dict(saved=h['saved']+s,profits=(h['profits']+[s+v])[-12:],weights=weights(b['tables']))

  if 'I' in q:

   b['owners']=list(owner.trace)

  return b

 for m in range(start+1,end+1):

  b=advance(a,m)

  if not d.mode:assert raw(b)==raw(e.get(n,m)),m

  if (m==start+2 or ('G' in q and m in (1,4,5))) and d.mode:

   p=Path('runs_g/'+key+'.gz')

   save(p,a)

   x=load(p)

   assert raw(a)==raw(x)

   assert raw(b)==raw(advance(x,m))

   try:guard(x,sig+'!',m-1)

   except ValueError:pass

   else:raise AssertionError

   p.unlink()

  st=b['state'];t=b['tables'];tx=t['transaction_results']

  if c['government']:sv.check(st['bonds'],pos(st))

  if 'life' in st:lifecycle.reconcile(st['life']['groups'],pos(st))

  bank=-Ledger(st).b['BANK','equity:net_worth'];assert bank>0

  assert all(not v for k,v in b['validation'].items() if 'residual' in k)

  assert all(not r['finance_residual_yen'] and not r['net_worth_residual_yen'] for r in t['institutional_income_saving'])

  for r in st['financial']:assert r['closing_liability_yen'] in (None,r['closing_asset_yen'])

  lm=t['labor_market'][0]

  assert (lm['population'],lm['labor_force'],lm['households'])==(1000,519,450)

  base=dict(job=key,m=m)
  if 'G' in q:
   detail.append(dict(**base,kind='home',**b['housing']))
   detail.append(dict(**base,kind='pool',**t['credit_bank'][0]))
   for x in st['credit_state']['vintages']:detail.append(dict(**base,kind='vintage',**x))
   for x in st['life']['groups']:
    if x['borrower']=='HH':detail.append(dict(**base,kind='legacy',**x))
   for k,field in [('loans_6d5','principal_yen'),('interest_receivable_6d5','unpaid_interest_yen')]:
    assert pos(st).get((k,'BANK','HH'),0)==sum(r[field] for r in st['credit_state']['homes'])
   assert sum(x['amount_yen'] for x in tx if x.get('reference_tx_id')=='R00607')==b['housing']['paid']

  detail.extend(dict(**base,**r) for r in d.log+owner.trace)

  if 'I' in q:

   ledger=Counter()

   for x in tx:

    if x['io_cell'].startswith(('M/','D/','Y/')):

     k=(x['phase'],x['buying_industry'],x['payer'],x['supply_industry'],x['recipient'],x['settlement'],x['item'])

     ledger[k,'units']+=quantity(x)

     ledger[k,'yen']+=x['amount_yen']

   for k,field in ledger:

    if field=='yen':

     phase,j,p,i,rec,mode,item=k

     detail.append(dict(**base,kind='trade',phase=phase,j=j,owner=p,supplier=i,recipient=rec,mode=mode,item=item,units=ledger[k,'units'],yen=ledger[k,'yen']))

   for i in t['subperiod_results']:

    assert i['production']==sum(x['actual'] for x in owner.trace if x['kind']=='output' and x['j']==i['industry'] and x['phase']==10*i['subperiod'])

   for i in t['institutional_income_saving']+t['credit_demand']+t['subperiod_results']:

    detail.append(dict(**base,kind='accounts',**i))

  for r in t['productive_fixed_capital']:

   f=r['industry'];assert not r['fixed_capital_residual_yen']

   sur=next(i for i in t['production_costs'] if i['industry']==f)['net_operating_and_mixed_yen']

   obs=st['capital_state'][f]['signals']['operating_and_mixed_yen']

   if 'R' in q:assert obs==sur

   signals.append(dict(**base,nominal=sur,next_signal=obs,**r))

   if f=='F6':c6=signals[-1]

  def stock(s,k,h):return pos(s).get((k,h,'BANK'),0)

  def due(s):return sum(v for (k,h,i),v in pos(s).items() if k.startswith('payable:') and i=='NPISH')

  opening=a['state']

  def flow(side,modes):return sum(x['amount_yen'] for x in tx if x[side]=='NPISH' and x['settlement'] in modes and x['recipient']!=x['payer'])

  paid=flow('payer',['cash','arrears_payment']);new=flow('payer',['accrual'])

  recovered=sum(x['amount_yen'] for x in tx if x['payer']=='NPISH' and x.get('arrears_instrument','').startswith('payable:') and x['settlement']=='arrears_payment')

  inc=flow('recipient',['cash','arrears_payment'])

  term=lambda s:stock(s,'bank_time_deposit','NPISH')

  dep=lambda s:stock(s,'bank_transaction_deposit','NPISH')

  assert due(opening)+new-recovered==due(st)

  assert dep(opening)+inc-paid+term(opening)-term(st)==dep(st)

  cr=[x for x in t['credit_demand'] if x['industry']=='F6']

  rows.append(dict(**base,hash=sha(raw(b)),resume=m==start+2 and bool(d.mode),**b['validation'],**gdp(t),bank=bank,

    HH=next(x for x in t['institutional_income_saving'] if x['sector']=='HH')['gross_disposable_income_yen'],

    consumption=t['monthly_macro'][0]['private_consumption'],ROW=sum(v for (k,h,i),v in pos(st).items() if h=='ROW' and k in ('bank_transaction_deposit','bank_time_deposit','treasury_bills','jgb') and i in ('G','BANK')),

    savings=outcome(t)[0],div=outcome(t)[1],F6div=next((x['paid'] for x in d.log if x.get('industry')=='F6'),5979862 if outcome(t)[1]==12763444 else None),

    signal=c6['operating_and_mixed_proxy_yen'],nom=c6['nominal'],plan=c6['replacement_plan_units'],actual=c6['acquired_yen'],funding=c6['funding_unexecuted_yen'],

    gap=sum(x['financing_gap_yen'] for x in cr),loan=sum(x['executed_yen'] for x in cr),

    prior=due(opening),new=new,recovered=recovered,due=due(st),inc=inc,paid=paid,deficit=paid+new-recovered-inc,dep=dep(st),draw=term(opening)-term(st),term=term(st)))

  info=dict(**base,kind='np',**b.get('decisionK',{}))

  info.update(next(r for r in t['institutional_income_saving'] if r['sector']=='NPISH'))

  info.update(book=npk.stock(st),redemption=sum(r['amount_yen'] for r in tx if r['recipient']=='NPISH' and r['item']=='jgb_redemption'))

  detail.append(info)

  for r in t['industry_production']:

   f=r['industry']

   rec=dict(**base,kind='supplier',**r)

   rec.update(next(i for i in t['production_costs'] if i['industry']==f))

   rec.update(inventory=sum(i['closing_units'] for i in t['inventory_rollforward'] if i['industry']==f and i['type']!='materials'),np_sales=sum(i['amount_yen'] for i in tx if i['payer']=='NPISH' and npk.PRIVATE in i['item'] and i['supply_industry']==f),jobs=sum(i.get('industry')==f for i in t['employment_people']))

   detail.append(rec)

  for name in ('financial_interest_classification','monthly_balance_sheets','financial_counterparts','capital_stock','government_results','labor_market','final_demand','monthly_macro','sector_flow_balance'):

   for r in t[name]:detail.append(dict(r,kind='d_'+name,**base))

  for r in tx:

   if True:

    detail.append(dict(r,kind='d_tx',**base))

  if 'X' in q:

   for r in t['household_price_response']:detail.append(dict(r,kind='family_f',**base))

  a=b

  print(key,m,rows[-1]['A'],new,recovered,flush=True)

 Path('runs_g/'+key+'.json').write_bytes(raw([rows,detail,signals]))

if __name__=='__main__':experiment(sys.argv[1])

