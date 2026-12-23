from d4 import *
from collections import Counter,defaultdict
from fractions import Fraction as Q
from engine import ref
from price_policy import quantity
from labor_policy import income_multiplier,BENEFIT
import ast
T=defaultdict(list)
def add(name,**row):T[name].append(row)
def table(n,m):return load(path(n,m))['tables']
def io(tx):return [x for x in tx if x['item'].startswith('FISIM_') and x['payer']=='HH' and x['settlement']=='memo']
def share(rows):
 total=sum(int(x['amount_yen']) for x in rows)
 return Q(sum(int(x['amount_yen']) for x in rows if x['io_cell'].startswith('Y/')),total) if total else Q()
alpha=share(io(ref('monthly_transaction_plan')))
assert 0<alpha<1
base=table('archive/base',1)
def hh(t):return [r for r in t['financial_interest_classification'] if r['user']=='HH' and r['producer']]
def key(x):return x['product'],x['producer']
rates={key(x):Q(x['service_yen'],x['opening_stock_yen']) for x in hh(base)}
for x in hh(base):
 add('rates',product=x['product'],producer=x['producer'],stock=x['opening_stock_yen'],cash=x['cash_interest_yen'],service=x['service_yen'],monthly_spread=str(rates[key(x)]),annual_reference='0.001',base_share=str(alpha))
print(alpha,flush=True)
def gdp(t):
 tx=t['transaction_results'];g=t['integrated_gdp'][0];v=t['nominal_real_gdp'][0]
 dyn=share(io(tx));old=sum(quantity(x) for x in io(tx) if x['io_cell'].startswith('Y/'))
 assert old==sum(quantity(x) for x in tx if x['item'].startswith('FISIM_') and x['io_cell'].startswith('Y/'))
 price=Q(str(t['price_adjustment'][-1]['price_index']))
 cpi=Q(str(v['cpi']))
 stock={}
 for r in hh(t):
    k=key(r);assert stock.setdefault(k,r['opening_stock_yen'])==r['opening_stock_yen']
 if ('loans','BANK') not in stock:
    # No interest row after contractual extinction. Confirm both independent sources.
    legacy=[r for r in t['legacy_service'] if r['contract']=='BANK-HH-240']
    pairs=[r for r in t['financial_counterparts'] if r['instrument_id']=='loans' and r['holder']=='BANK' and r['issuer']=='HH']
    assert len(legacy)==len(pairs)==1 and legacy[0]['month']>240
    assert legacy[0]['opening']==legacy[0]['principal_yen']==legacy[0]['interest']==0
    assert pairs[0]['opening_yen']==pairs[0]['closing_asset_yen']==pairs[0]['closing_liability_yen']==0
    stock['loans','BANK']=0
 assert stock.keys()==rates.keys(),stock
 volume={k:rates[k]*p/cpi for k,p in stock.items()}
 loan=sum(x for k,x in volume.items() if k[0]=='loans');dep=sum(volume.values())-loan
 A=g['old_io_real_gdp_yen'];B=g['real_production_yen']
 b=B-A+old
 assert b==round(g['estimated_hh_final_fisim_yen']/price)
 assert A==v['real_production_yen']==v['real_expenditure_yen']
 assert B==g['real_expenditure_yen'] and g['production_yen']==g['income_yen']==g['expenditure_yen']
 assert sum(round(r['service_yen']*dyn) for r in hh(t))==g['estimated_hh_final_fisim_yen']
 new=round((loan+dep)*alpha);C=A-old+new
 assert C==v['real_expenditure_yen']-old+new
 return dict(A=A,removed=old,B_added=b,B=B,nominal=g['production_yen'],dynamic_share=float(dyn),fixed_share=float(alpha),CPI=float(cpi),F6_price=float(price),loan_volume=float(loan),deposit_volume=float(dep),C_added=new,C=C,C_minus_B=C-B,volume_only=A-old+round((loan+dep)*dyn),share_only=A-old+round(sum(round(x['service_yen']*alpha) for x in hh(t))/price),all_HH_final_upper_scenario=A-old+round(loan+dep),B_nominal_HH=g['estimated_hh_final_fisim_yen'])
cfg=dict(income=True,income_response='1/3')
def mult(actual,reference,size=1):
 return income_multiplier({'h':dict(reference=reference,comparable_income=actual)},cfg,{'h':size})['h']
for field in ['wage','property','benefit','mixed','tax','social','unpaid','recovery','short','zero','tiny','price']:
 for dx in (-10000,10000):
    a=0 if field=='zero' else 1 if field=='tiny' else 300000
    change=0 if field in ('recovery','price') else -dx if field in ('tax','social') else dx
    old=a+(dx if field in ('property','benefit','mixed') else 0)
    cur=a+change
    cost=Q(11,10) if field=='price' else 1
    cash=50000 if field=='short' else 300000+(dx if field=='recovery' else 0 if field=='unpaid' else change)
    want=round(150000*mult(cur,a))
    assert (mult(cur,a)-1)*change>0 if change else mult(cur,a)==1
    add('boundary',field=field,delta=dx,accrual=cur,cash=cash,price=float(cost),legacy=float(mult(cur,old)),legacy_gap_example=float(mult(cur+5000,old)),fixed=float(mult(cur,a)),desired=want,artificial_cash_limited_units=min(want,int(cash/cost)))
anchor=json.loads(Path('anchor.json').read_bytes())
def audit(n,m,prior,group):
 a=load(path(n,m));state=a['state'];t=a['tables'];v=a['validation']
 k=dict(group=group,case=n,month=m)
 before=sha(raw(a));metric=gdp(t);assert before==sha(raw(a))
 assert sim.digest(state)==a['state_sha256']
 assert t['state_continuity'][0]['opening_sha256']==sim.digest(prior)
 lm=t['labor_market'][0]
 assert lm['population']==1000 and lm['households']==450 and lm['employed']+lm['unemployed']==519
 assert all(not row['net_worth_residual_yen'] and not row['finance_residual_yen'] for row in t['institutional_income_saving'])
 assert not any(v[x] for x in v if 'residual' in x)
 assert all(x['closing_units']==x['opening_units']+x['added_units']-x['removed_units'] for x in t['inventory_rollforward'])
 for x in state['financial']:
    assert int(x['opening_yen'])>=0
    if x['issuer']:assert int(x['closing_asset_yen'])==int(x['closing_liability_yen'])
 if group=='main':
    assert raw(check(t,state,prior,Ledger,sim,m))==raw(v)
    if n=='M0':assert raw(a)==raw(load(path('Z0',m)))
    if n=='M2':
        assert raw(a)==raw(load(path('M2repeat',m)))
        if m>=55:assert raw(a)==raw(load(path('M2resume',m)))
        assert all(x['reference']==anchor[h] for h,x in state['labor_state']['income'].items())
 add('checks',**k,ledger_before=before,ledger_after=sha(raw(a)),state=a['state_sha256'],sfc=v['sfc_journal_residual_yen'],stock=v['stock_rollforward_residual_yen'],gdp=v['gdp_bridge_residual_yen'],continuity=v['continuity_residual'],regression='Z0' if n=='M0' else '',repeat=n=='M2',resume=n=='M2' and m>=55)
 tx=t['transaction_results'];bank=t['credit_bank'][0];hhp=t['household_price_response']
 pro={r['industry']:r['output'] for r in t['industry_production']}
 add('bridge',**k,**metric,**pro,production=sum(pro.values()),employed=lm['employed'],di=lm['nominal_di_yen'],cash_di=lm['cash_di_yen'],hh_deposit=lm['household_closing_liquid_yen'],desired=sum(x['desired_units'] for x in hhp),realized=sum(x['realized_units'] for x in hhp),equipment=sum(x['units'] for x in t['equipment_deliveries']),investment=t['monthly_macro'][0]['private_gfcf_incl_housing'],credit=bank['executed_yen'],capacity=bank['credit_capacity_yen'],bank_equity=bank['closing_bank_equity_yen'],roll=sum(x.get('refi_request',0) for x in t['credit_demand']),bank_interest=sum(x['cash_interest_yen'] for x in t['financial_interest_classification'] if x['recipient']=='BANK'),legacy_principal=sum(x['amount_yen'] for x in tx if x['item']=='legacy_principal' and x['settlement']=='arrears_payment'))
 if group=='main':
    people=Counter((p['household'],p['employment_state']) for p in t['employment_people'])
    for x in t['household_income']:
        h=x['household'];b=prior['labor_state']['income'][h];den=anchor[h] if n=='M2' else b['reference']
        add('families',case=n,**x,workers=people[h,'employee'],unemployed=people[h,'unemployed'],prior_di=b['comparable_income'],reference_used=den,multiplier=float(mult(b['comparable_income'],den,x['members'])),fixed_reference=anchor[h])
    for label,fn in [('workers',lambda x:x['workers']>0),('unemployed',lambda x:x['unemployed']>0),('mixed',lambda x:bool(x['mixed_statistical'])),('benefit_half',lambda x:x.get('benefits',0)*2>=max(x['nominal_di_yen'],1)),('benefit_below',lambda x:x.get('benefits',0)*2<max(x['nominal_di_yen'],1)),('single',lambda x:x['members']==1),('multiple',lambda x:x['members']>1)]:
        z=[x for x in T['families'][-450:] if fn(x)]
        if z:add('groups',**k,label=label,count=len(z),mean_multiplier=sum(x['multiplier'] for x in z)/len(z),property=sum(x.get('property_income',0) for x in z),cash=sum(x['cash_di_yen'] for x in z))
    for x in tx:
        if x['recipient']=='HH' and (x['item']=='wage' or x['item'] in BENEFIT or x['settlement']=='arrears_payment'):
            add('cash',**k,item=x['item'],tx=x['tx_id'],mode=x['settlement'],amount=x['amount_yen'],cash=x['posted_cash_yen'])
 if group=='rate':
    rows=t['legacy_service']
    assert sum(x['principal_paid'] for x in rows)==T['bridge'][-1]['legacy_principal']
    for h in sorted(set(x['borrower'] for x in rows)):
        a1=[x for x in rows if x['borrower']==h]
        add('debt',**k,borrower=h,**{key:sum(x[key] for x in a1) for key in ['opening','interest','paid_interest','scheduled','principal_paid','unpaid','overdue','principal_yen']})
 if group=='search':
    for x in t['subperiod_results']:add('search',case=n,**x)
 if group in ('main','rate'):
    for x in t['institutional_income_saving']:
        if x['sector'] in ('BANK','OFI','CB'):
            tax=next((r for r in t['fiscal_corporate_tax'] if r['sector']==x['sector']),{})
            add('financial',case=n,**x,tax_assessed=tax.get('tax_assessed_yen'),paid=tax.get('tax_paid_yen'))
    for x in t['credit_demand']:add('review',case=n,**x)
    loans=Counter()
    for x in prior['financial']:
        if x['holder']=='BANK' and x['instrument_id'].startswith('loans'):loans[x['issuer']]+=int(x['opening_yen'])
    assert sum(loans.values())==bank['opening_bank_loans_yen'],loans
    add('bank',case=n,**bank,**loans)
 return state
for n in ['M0','M2']:
 s=load(path('baseline',53))['state']
 for m in range(54,57):s=audit(n,m,s,'main')
for n in ['L01','L2','B1_L1_SHORT','B3_L1_BASE','C1','C4']:
 start=dict(B1_L1_SHORT=1,B3_L1_BASE=2,C1=64,C4=64).get(n,0)
 folder='archive/'+n
 s0=load(path(folder,start))['state']
 other='archive/L2' if not start else folder+'-S'
 assert raw(s0)==raw(load(path(other,start))['state'])
 for d in ([folder,other] if start else [folder]):
    s=s0
    for m in range(start+1,(12 if not start else 67 if start==64 else start+2)+1):s=audit(d,m,s,'search' if start else 'rate')
 print(n,flush=True)
for name,rows in T.items():
 with open('D6_'+name+'.csv','w',encoding='utf-8-sig',newline='') as f:
    w=csv.DictWriter(f,list(dict.fromkeys(k for x in rows for k in x)));w.writeheader();w.writerows(rows)
