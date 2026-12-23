"""Split the old nonmarket carve-out before any price or buyer response."""
from sourcec import read
from fractions import Fraction
from engine import spread,val
def split(rows):
 x={t['tx_id']:t for t in rows}
 old=x['R00770']
 data=read('products_d.csv')
 assert len(data)==7 and val(old)==9940207 and old['recipient']==old['payer']=='NPISH'
 def monthly(key):
  return round(Fraction(sum(int(r[key]) for r in data)*10**9,127094745*12))
 own=monthly('NPISH')
 sale=monthly('HH')
 # Undo excessive deduction from the two existing market seller rows.
 extra=val(old)-own-sale
 inc=spread(extra,{k:val(x[k]) for k in ('R00771','R00772')})
 result=[]
 for t in rows:
  key=t['tx_id']
  if key=='R00770':
   result.extend([dict(t,amount_yen=own,source='IO 721200 NPISH own consumption'),
    dict(t,tx_id='R00770-H',payer='HH',settlement='cash',amount_yen=sale,item='private_consumption',source='IO 721100 HH purchase; cash settlement proxy',asset_liability_effect='payment rail')])
  elif key in inc:
   result.append(dict(t,amount_yen=val(t)+inc[key],source='restore market residual in original proportions'))
  else:result.append(t)
 assert sum(map(val,result))==sum(map(val,rows))
 assert len(set(t['tx_id'] for t in result))==len(result)
 return result
