from audB import *
import zipfile,statistics
sys.path.insert(0,str(base.parent))
import revenue101
def metrics(j,mode,i,m):
 e=j['engine'];t=e['tables'];tx=t['transaction_results'];d=j['d'];h={r['sector']:r for r in t['institutional_income_saving']}
 a=t['integrated_gdp'][0];ng=t['nominal_real_gdp'][0];lm=t['labor_market'][0]
 out=dict(mode=mode,seed=i,m=m,gdp=a['production_yen'],real=a['real_production_yen'],employed=lm['employed'],employees=lm['employees'],income=h['HH']['gross_disposable_income_yen'],cons=h['HH']['final_use'],poor=sum(n>0 for n in d['gap']),gap=sum(d['gap']),exports=ng['nominal_exports_yen'],imports=ng['nominal_imports_yen'],investment=sum(r['acquired_yen'] for r in t['productive_fixed_capital']),fiscal=h['G']['net_lending_yen'])
 b=Counter()
 for r in t['monthly_balance_sheets']:
  p=r['sector'];side=r['side'];n=r['closing_yen'];k=r['item'].split(' / ')[0]
  b[p,side]+=n
  if side=='financial_asset':b[p,k]+=n
 for p in ['NFC','ROW','BANK','OFI','CB']:
  for k in ['financial_asset','liability','nonfinancial_asset','equity','bank_transaction_deposit','bank_time_deposit','currency']:out[p+'_'+k]=b[p,k]
  out[p+'_NFA']=b[p,'financial_asset']-b[p,'liability']
 out['domestic_NFA_exROW']=-out['ROW_NFA']
 out['ROW_bonds']=sum(b['ROW',k] for k in ['treasury_bills','jgb','local_bonds'])
 c=Counter();g=Counter();dues=Counter()
 for r in tx:
  k=r['reference_tx_id'];v=r['amount_yen'];s=r['settlement'];item=r['item']
  if s in ('cash','arrears_payment'):
   z=revenue101.identify(r)
   if z and z[0]=='tax':c['tax']+=z[-1]*v
  if item in ('row_subscription','row_term_placement'):c[item]+=v
  if item=='external_property_income_reinvested':g[k,'D43']+=v
  else:g[k,s]+=v
  if r['payer']=='NFC' and item in ('domestic_vat','other_production_tax','inventory_import_tax','loans_legacy_interest','other_bonds_legacy_interest'):g[item,s]+=v
 for r in t['financial_counterparts']:
  k=r['instrument_id']
  if k.startswith('payable:'):dues[k[8:]]+=r['closing_asset_yen']
 for x in ['tax','row_subscription','row_term_placement']:out[x]=c[x]
 if mode!='old':assert c['tax']==sum(r['amount_yen'] for r in t['government_results'] if r['metric']=='tax')
 for k,n in [('R01021',16730432),('R01022',5242152)]:
  for s in ['cash','accrual','arrears_payment','D43']:out[k+'_'+s]=g[k,s]
  out[k+'_plan']=n;out[k+'_short']=n-g[k,'cash'];out[k+'_stock']=dues[k]
  assert g[k,'D43']==(2884921 if k=='R01021' else 566703)
 out['net_property']=sum(g['R01021',s]-g['R01022',s] for s in ('cash','accrual','D43'))
 out['net_cash']=sum(g['R01021',s]-g['R01022',s] for s in ('cash','arrears_payment'))
 for k,ids in [('domestic_vat',[r['tx_id'] for r in tax if r['item']=='domestic_vat']),('other_production_tax',[r['tx_id'] for r in tax if r['item']=='other_production_tax']),('inventory_import_tax',['R00602']),('OFIloan',['R01025-I2']),('bonds',['R01025-I3','R01025-I4'])]:
  for s in ['cash','accrual','arrears_payment']:out[k+'_'+s]=sum(g[key,s] for key in ids)
  out[k+'_stock']=sum(dues[key] for key in ids)
 for q in t['industry_liquidity']:
  out['shortage_'+q['industry']]=q['unmet_yen']
 return out
