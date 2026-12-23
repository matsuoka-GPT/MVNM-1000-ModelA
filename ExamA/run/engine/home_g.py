"""Purchase financing adapter. Shared bank pool, delivery-only draw."""
from fractions import Fraction as Q
import credit_policy as cp,renew
from engine import spread,val
from price_policy import invoice,affordable_units
active=None
projects=False
def split(limit,eligible):
 return spread(min(limit,sum(eligible.values())),eligible)
def screen(price,own,income,life,service,ticket,band,rate,term,ltv,ratio):
 need=max(0,price-own)
 head=max(0,min(income*ratio,income-life)-service)
 cap=int(head/(Q(1,term)+rate))
 collateral=int(min(price*ltv,own*ltv/(1-ltv)))
 qualified=min(need,cap,collateral)
 return dict(need=need,head=int(head),capacity=cap,collateral=collateral,application=need,
             eligible=min(qualified,ticket) if band=='partial' else qualified if band=='normal' else 0)
def review(c,groups,m,s):
 x=active
 assert renew.window and m==x['month']
 loans=c.setdefault('homes',[])
 pool=c['vintages']
 hh=[g for g in groups if g['borrower']=='HH']
 assert {g['lender'] for g in hh}=={'BANK'} and x['ofi_interest']>0
 if m>1:
  for g in hh:
   if g['lender']=='BANK' and not(g['missed_months'] or g['prior_due'] or g['prior_interest']):
    renew.add(pool,'HH',g['contract'],m-1,g['principal_paid'],80)
  for g in loans:
   if g.get('paid_month')==m-1:renew.add(pool,'HH',g['loan_id'],m-1,g['normal_paid'],80)
 ticket=renew.balance(c,'HH')
 due=x['ofi_interest']+sum(g['scheduled']+g['interest']+g['prior_interest'] for g in hh)
 extra=sum(sum(cp.dues(g,m))+g['unpaid_interest_yen'] for g in loans)
 x.update(ticket=ticket,legacy_due=due,new_due=extra,legacy_stock=sum(g['opening'] for g in hh),band=s['band'],
          own=max(0,x['cash']-x['reserve']-due-extra),draw=0,paid=0,ordered=0)
 if x['test']:x['own']=min(x['own'],1800000)
 x.update(screen(x['price'],x['own'],x['income'],x['life'],due+extra,ticket,s['band'],Q(x['rate']),240,Q(4,5),Q(1,2)))
 if any(g['missed_months'] for g in hh+loans):x['eligible']=0
 return x['eligible']
def plan(source,price,cash,c):
 x=active
 t=next(t for t in source if t['tx_id']=='R00607')
 assert t['payer']=='HH' and t['settlement']=='cash'
 wages=sum(val(r) for r in source if r['item']=='wage' and r['recipient']=='HH' and r['payer']!='HH' and r['settlement']=='cash')
 life=sum(val(r) for r in source if r['payer']=='HH' and r['recipient']!='HH' and r['settlement']=='cash' and 'private_consumption' in r['item'])
 income=c.get('hh_wages',wages)
 x['ofi_interest']=sum(val(t) for t in source if t['payer']=='HH' and t['recipient']=='OFI' and t.get('financial_product')=='loans')
 if projects:x['index23']=str(price(t))
 x.update(price=invoice(val(t),price(t)),income=income,life=life//2,reserve=life,cash=cash)
def order(ts,w,price):
 if projects:return __import__('renew23').order(ts,w)
 for j,t in enumerate(ts):
  if t['tx_id']=='R00607':
   x=active
   w[j]=affordable_units(w[j],price(t),x['own']+x['approved']-x['ordered'])
   x['ordered']+=invoice(w[j],price(t))
 return sum(w)
def post(tx,template,cash,n,mode,tag,phase):
 if not n:return
 draw=mode=='credit_draw'
 r=cp.credit_tx(template,len(tx),'',n,mode,tag,phase)
 r.update(payer='BANK' if draw else 'HH',recipient='HH' if draw else 'BANK')
 tx.append(r)
 if mode!='credit_interest_accrued':cash['HH']+=n if draw else -n
 assert cash['HH']>=0
def funding(n,cash,x):
 left=x['approved']-x['draw']
 own=min(cash,x['own']-x['paid']+x['draw'])
 return min(n,own+left,own*5+max(0,x['paid']*4-x['draw']*5))
def deliver(n,tx,t,cash,phase):
 x=active
 x['paid']+=n
 draw=max(0,x['paid']-x['own']-x['draw'])
 x['draw']+=draw
 assert x['draw']<=x['approved'] and x['draw']*5<=4*x['paid']
 post(tx,t,cash,draw,'credit_draw','H%06d'%x['month'],phase)
def finish(c,s,tx,t,cash,m):
 x=active
 n=x['draw']
 if projects:
  x.update(nfc23=s['executed_yen'],limit23=s['credit_capacity_yen'])
  __import__('renew23').issue(c,m)
 elif n:
  r=dict(industry='HH',refi_request=min(n,x['ticket']))
  renew.take(c,r,n)
  c['homes'].append(dict(loan_id='H%06d'%m,borrower='HH',lender='BANK',purpose='housing',industry='HH',
     issued_month=m,issued_yen=n,principal_yen=n,term_months=240,monthly_rate=x['rate'],unpaid_interest_yen=0,
     delinquent_principal_yen=0,missed_months=0))
 if not projects:x['schedule']=cp.service({'loans':c['homes']},lambda f:cash['HH'],m,lambda f,v,mode,tag:post(tx,t,cash,v,mode,tag,66))
 c['hh_wages']=sum(val(r) for r in tx if r['item']=='wage' and r['recipient']=='HH' and r['payer']!='HH' and r['settlement']=='cash')
 x.update(nfc=s['executed_yen'],limit=s['credit_capacity_yen'],capital=s['capital_limit_yen'],liquidity=s['liquidity_limit_yen'],ratio=s['equity_to_loans'])
 assert x['nfc']+x['approved']<=x['limit']
 s.update(hh_draw=n,hh_approved=x['approved'])
