from precheck import *
import time,zipfile,collections
from collections import Counter
sys.path.insert(0,str(run/'engine'))
import revenue101
from audB import tax
from common_metrics import metrics
def obs(j,c,m):
 e=j['engine'];t=e['tables'];tx=t['transaction_results'];mode,i=c.split('_')
 out=metrics(j,mode,int(i),m)
 gov={r['metric']:r['amount_yen'] for r in t['government_results']}
 g=next(r for r in t['monthly_balance_sheets'] if r['sector']=='G' and r['item']=='government_deposit / CB' and r['side']=='financial_asset')
 assert g['closing_yen']==gov['deposit_close']
 ng=t['nominal_real_gdp'][0]
 out.update(cpi=ng['cpi'],deflator=ng['deflator'],hh_nom=ng['nominal_consumption_yen'],hh_real=t['monthly_macro'][0]['private_consumption'],gov_cash=gov['deposit_close'],cash_change=g['transaction_change_yen'],social=gov['social_contribution'],gov_spend=-sum(gov[k] for k in ['interest','government_consumption','benefits','fixed_capital','other_payments']),essential=sum(j['d']['essential']),optional=sum(j['d']['optional']))
 out['paired']=sum(r.get('paired_yen',0) for r in tx if r['reference_tx_id']=='R01021')
 for r in t['institutional_income_saving']:
  p=r['sector'];out[p+'_di']=r['gross_disposable_income_yen']
  if p in ['HH','G','NPISH']:
   for k in ['financial_asset','liability']:out[p+'_'+k]=sum(y['closing_yen'] for y in t['monthly_balance_sheets'] if y['sector']==p and y['side']==k)
   out[p+'_NFA']=out[p+'_financial_asset']-out[p+'_liability']
  if p=='G':out['gov_use']=r['final_use']
 counts=Counter();vats=Counter();prices={r['industry']:(Q(e['state']['price_signals'][r['industry']]['index']),Q(r.get('b4_premium','0'))) for r in t['price_adjustment']}
 ks=factors(mode);base={};vatids=set();sales=Counter()
 for r in tx:
  n=r['amount_yen'];s=r['settlement'];rid=r['reference_tx_id'];hit=revenue101.identify(r);item=r['item']
  if hit:
   a,title,p,sign=hit
   if a=='tax':
    key={'家計所得税':'incomeTax','非金融法人所得税':'corpTax','金融法人所得税':'corpTax','その他生産税':'productionTax','国内VAT':'vat'}.get(title,'importTax' if title.startswith('import_tax') or title=='在庫輸入税' else 'otherTax')
    counts[key,s]+=sign*n
    if key=='vat':
     vatids.add(rid)
     if s!='arrears_payment':
      f=r['buying_industry'];vats[rid,f]+=n
      if 'b4_base' in r:base[rid,f]=r['b4_base']
     else:assert n<=sum(int(v['opening_yen']) for v in t['financial_counterparts'] if v['instrument_id']==r['arrears_instrument'] and v['holder']=='G' and v['issuer']==p),(c,m,rid,n)
   elif a=='social_contribution' and s!='accrual':counts['social']+=sign*n
  if item=='wage':counts['wage',s]+=n
  if r['payer']=='HH' and r['recipient']=='NFC' and s=='cash' and r['io_cell'].endswith('/private_consumption/domestic_month_yen'):
   f=r['supply_industry'];u=r['reference_units'];p,q=prices[f]
   assert round(u*(p+q))==n,(c,m,n,u,p,q)
   sales[f,'pass']+=n-round(u*p);sales[f,'units']+=u;sales[f,'retail']+=n
  if r['payer']=='NFC' and r['recipient']=='ROW' and 'subscription' in item:counts['out_equity']+=n
 for k in ['vat','productionTax','incomeTax','corpTax','importTax','otherTax','wage']:
  out[k]=counts[k,'cash']+counts[k,'arrears_payment'];out[k+'_due']=counts[k,'cash']+counts[k,'accrual']
  out[k+'_new']=counts[k,'accrual'];out[k+'_recovered']=counts[k,'arrears_payment']
 out['vat_current']=counts['vat','cash']
 keys=['vat','productionTax','incomeTax','corpTax','importTax','otherTax']
 assert sum(out[k] for k in keys)==out['tax'] and counts['social']==out['social'],(c,m,counts['social'],out['social'])
 out['tax_due']=sum(out[k+'_due'] for k in keys);out['nonvat']=out['tax']-out['vat']
 out['equity_out']=counts['out_equity']
 for k,f in vats:
  n=base.get((k,f),vats[k,f]);assert round(n*ks[f])==vats[k,f],(c,m,k,n,ks[f],vats[k,f])
  sales[f,'base']+=n;sales[f,'assessed']+=vats[k,f]
 out['vat_base']=sum(sales[f,'base'] for f in ks);out['extra']=out['vat_due']-out['vat_base']
 out['pass_yen']=sum(sales[f,'pass'] for f in ks);out['units']=sum(sales[f,'units'] for f in ks);out['unpassed']=out['extra']-out['pass_yen']
 for r in t['production_costs']:
  f=r['industry'];out.update({f+'_'+k:v for k,v in dict(output=r['output_units'],sales=r['nominal_sales_yen'],surplus=r['net_operating_and_mixed_yen'],premium=float(prices[f][1]),**{k:sales[f,k] for k in ['units','pass','base','assessed','retail']}).items()})
 assert min(r['minimum_yen'] for r in t['industry_liquidity'])>=0
 out['gov_arrears']=sum(r['closing_asset_yen'] for r in t['financial_counterparts'] if r['issuer']=='G' and r['instrument_id'].startswith('payable:'))
 return out


