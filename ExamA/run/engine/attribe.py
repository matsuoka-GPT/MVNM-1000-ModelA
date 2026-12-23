"""IO buyer correction before behavioural responses. Seller shares are proxies."""
from sourcec import read
from fractions import Fraction
from engine import spread,val
from collections import Counter
def split(rows):
 data=read('linked_d.csv')
 assert len(data)==509
 def amount(f,b,k):
  return round(Fraction(sum(int(r[k]) for r in data if r['sector']==f and r['boundary']==b)*10**9,127094745*12))
 x={r['tx_id']:dict(r) for r in rows}
 for f,ids in [('F3',['R00631','R00632']),('F4',['R00668','R00669']),('F6',['R00771','R00772'])]:
  g=amount(f,'government','HH')
  n=amount(f,'market_proxy','NPISH')
  weights={i:val(x[i]) for i in ids}
  if g:
   x[ids[0]+'-G']=dict(x[ids[0]],tx_id=ids[0]+'-G',recipient='G',amount_yen=g,source='government product HH column; settlement proxy')
  for i,b in spread(n,weights).items():
   t=x[i]
   if b:x[i+'-N']=dict(t,tx_id=i+'-N',payer='NPISH',settlement='cash',asset_liability_effect='payment rail',amount_yen=b,source='NPISH market purchase; proxy supplier mix')
   t['amount_yen']=weights[i]-b-spread(g,weights)[i]
   assert t['amount_yen']>=0
  if f=='F6':
   # undo only the portion identified as household fees
   t=x['R00775'];t['amount_yen']=val(t)-g
   for i,b in spread(g,{k:val(x[k]) for k in ['R00776','R00777']}).items():x[i]['amount_yen']=val(x[i])+b
 def totals(rs):
  z=Counter()
  for t in rs:z[t['io_cell']]+=val(t)
  return z
 assert totals(rows)==totals(x.values()) and len(x)==len(rows)+6
 return list(x.values())
