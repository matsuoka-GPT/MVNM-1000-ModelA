"""Monthly, pre-order NPISH replacement budget. No postings here."""
from fractions import Fraction
P='NPISH'
BASE=158190647
PRIVATE='private_gfcf_incl_housing'
def stock(state):
 return sum(int(x.get('closing_yen',x['amount_yen'])) for x in state['balance_sheet'] if x['sector']==P and x['item'] in ('buildings_structures','equipment','intellectual_property'))
def budget(cash,due,operating,other=0):
 return max(0,cash-due-operating-other)
def need(real,loss,reference):
 return min(reference,max(0,BASE-real+loss))
def start(a,positions):
 s=a['state']
 cash=positions.get(('bank_transaction_deposit',P,'BANK'),0)
 due=sum(v for (k,h,i),v in positions.items() if k.startswith('payable:') and i==P)
 prev=a.get('tables',{}).get('transaction_results',[])
 op=sum(t['amount_yen'] for t in prev if t['payer']==P and t['recipient']!=P and t['settlement'] in ('cash','accrual') and PRIVATE not in t['item'])
 real=a.get('np_real',stock(s))
 return dict(real=real,opening=stock(s),cash=cash,priority=due,operating=op)
def prepare(x,source,price,invoice):
 if not x['operating']:
  x['operating']=sum(int(t['amount_yen']) for t in source if t['payer']==P and t['recipient']!=P and t['settlement']=='cash' and PRIVATE not in t['item'])
 goods=[t for t in source if t['payer']==P and PRIVATE in t['item']]
 ref=sum(int(t['amount_yen']) for t in goods)
 loss=sum(int(t['amount_yen']) for t in source if t['payer']==P and t['item'] in ('ordinary_cfc','social_cfc'))
 wish=need(x['real'],loss,ref)
 funds=budget(x['cash'],x['priority'],x['operating'])
 # Upper bound for rounding across quarterly invoices.
 cost=sum(int(t['amount_yen'])*price(t) for t in goods if t['settlement']=='cash')
 margin=4*sum(t['settlement']=='cash' and price(t)!=1 for t in goods)
 ratio=min(Fraction(wish,ref),Fraction(max(0,funds-margin),1)/cost) if cost and ref else Fraction(0)
 x.update(reference=ref,loss=loss,need=wish,funds=funds,share=str(ratio),ordered=0,invoice_plan=0)
def split_month(value,share,k):
 # Floor once per template. Allocate the remainder in the first phases.
 assert 0<=k<4 and 0<=share<=1 and value>=0
 q,r=divmod(int(value*share),4)
 return q+int(k<r)
def adjust(x,ts,weights,price,invoice,k):
 a=Fraction(x['share'])
 for i,t in enumerate(ts):
  if t['payer']==P:
   weights[i]=v=split_month(int(t['amount_yen']),a,k)
   x['ordered']+=v
   if t['settlement']=='cash':x['invoice_plan']+=invoice(v,price(t))
 return weights
def close(x,t,s,quantity):
 np=next(r for r in t['institutional_income_saving'] if r['sector']==P)
 tx=[r for r in t['transaction_results'] if r['payer']==P and PRIVATE in r['item']]
 delivered=sum(quantity(r) for r in tx)
 assert all(r['settlement']!='accrual' for r in tx)
 assert sum(r['amount_yen'] for r in tx)==np.get('capital_formation',0)
 assert stock(s)==x['opening']+np.get('capital_formation',0)-np['cfc']
 assert x['invoice_plan']<=x['funds'] and delivered<=x['ordered']<=x['need']
 x.update(delivered=delivered,closing=stock(s),real_end=x['real']+delivered-np['cfc'],deferred=x['need']-x['ordered'],short=x['ordered']-delivered)
 assert x['real_end']>=0
 return x['real_end']
active=None


