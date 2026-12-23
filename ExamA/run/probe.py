from collections import Counter
import json
advance=False
improve=False
log=[]
def budget(A):
 rows=[r for r in A['source'] if r['payer']=='G' and r['recipient']!='G' and r['settlement']=='cash' and r['item'] in ('government_consumption','import_government_consumption','domestic_input','import_intermediate','public_gfcf','import_public_gfcf')]
 assert len(set(r['tx_id'] for r in rows))==len(rows)
 n=sum(A['invoice'](int(r['amount_yen']),A['price'](r)) for r in rows)
 import sovereign
 if sovereign.split:
  previous=A['state'].get('bonds',{}).get('budget',{}).get('incoming',[0]*4)
  sovereign.treasury.plan(A['desk_g'],n,previous,sovereign.forecast)
 g=A['cash']['G'];gap=max(0,n-g)
 paid=A['desk_g'].issue(gap,'procurement',A['emit']) if advance else 0
 log.append(dict(type='budget',plan=n,deposit=g,gap=gap,issued=paid,after=A['cash']['G']))
def check(A):
 F=A['F'];k=A['k'];base=A['output'];upper=A['material_cap'];plan=A['plan']
 funds=dict(A['cash'],**{f:A['wallet'].usable(f,'working') for f in F})
 ss=[i for i in A['SERVICES'] if A['input_kind'](i)=='T1']
 req={(i,j):[A['inputs'](v,j,k) for v in [A['d'][i,j],*A['m'][i,j]]] for i in ss for j in F}
 log.append(dict(type='state',q=k+1,cap=upper,plan=plan,funds=funds,raw=str(A['raw']),finished=str(A['finished']),prices=str(A['prices']),requirements=str(req)))
 best=base
 for power in [-2,-1,*range(0,27)]:
  x=base if power==-2 else {j:upper[j]+1 if power==-1 else upper[j]//(2**power) for j in F}
  spent=Counter();used=Counter();goods=0
  errors=[]
  for j,v in x.items():
   if not 0<=v<=min(plan[j],upper[j]):errors.append('cap')
   for i in A['GOODS']:
    need=A['amount'](sum(A['inputs'](z,j,k) for z in [A['d'][i,j],*A['m'][i,j]]),j,v)
    if A['input_kind'](i,j)=='T2' and need>A['raw'][i,j]:errors.append('stock')
    goods+=need
   for i in ss:
    for cid,z in zip([f'D/{i}/{j}',f'M/{i}/{j}/border_month_yen',f'M/{i}/{j}/tax_month_yen'],req[i,j]):
     amt=A['amount'](z,j,v)
     if cid.startswith('D'):used[i]+=amt
     A['charge'](cid,amt,spent)
  errors.extend(i for i in ss if used[i]>x[i])
  errors.extend('cash'+i for i,v in spent.items() if v>funds.get(i,0))
  log.append(dict(type='candidate',q=k+1,power=power,output=sum(x.values()),vector=x,errors=str(errors),goods=goods,service=sum(used.values()),cash=sum(spent.values()),charges=dict(spent)))
  if not errors and sum(used.values()) and sum(spent.values()) and all(x[j]>=best[j] for j in F):best=x
 return best if improve else base
