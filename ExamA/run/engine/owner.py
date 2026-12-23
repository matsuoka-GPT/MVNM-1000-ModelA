"""Within-period buyer budgets. No additional stocks or settlement accounts."""
from engine import val,apportion,spread
from collections import Counter,defaultdict
from fractions import Fraction
trace=[]
def account(t):
 return t['buying_industry'] if t['payer']=='NFC' else t['payer']
def caps(costs,available):
 return {p:min(Fraction(1),Fraction(max(0,available[p]),v)) for p,v in costs.items() if v}
def split(n,weights):
 if not n:return [0]*len(weights)
 assert 0<n<=sum(weights),(n,sum(weights))
 if n==sum(weights):return weights
 return apportion(n,weights)
class Budget:
 def __init__(self,source,templates,price,invoice,month):
  trace.clear()
  self.templates=templates;self.price=price;self.invoice=invoice
  self.material={}
  self.weights=defaultdict(Counter);self.alloc={};self.month=month
  evidenced={(t['buying_industry'],t['payer']) for t in source if t['io_cell'].startswith(('D/','M/')) and val(t)}
  for t in source:
   if (t['buying_industry'],t['payer']) not in evidenced:continue
   if t['io_cell'].startswith(('D/','M/')) or t['gdp_component'] in ('compensation','cfc'):
    self.weights[t['buying_industry']][t['payer']]+=abs(val(t))
 def bill(self,t,n):
  if t['settlement']!='cash' or (t['payer']==t['recipient'] and (t['payer']!='NFC' or t['buying_industry']==t['supply_industry'])):return 0
  return self.invoice(n,self.price(t))
 def fund(self,cells,available,phase,stage):
  total=Counter();parts={};by=defaultdict(Counter);count=Counter()
  for cid,n in cells.items():
   rows=self.templates[cid];self.alloc.pop(cid,None)
   if not n:continue
   parts[cid]=apportion(n,[abs(val(t)) for t in rows])
   for t,v in zip(rows,parts[cid]):
    p=account(t);cost=self.bill(t,v)
    if cost:
     total[p]+=cost;count[p]+=1
     by[cid.split('/')[2]][p]+=cost
  limit=caps(total,available)
  for p,v in total.items():
   if v>available[p]:limit[p]=Fraction(max(0,available[p]-count[p]),v)
  result=dict(cells)
  if stage=='goods' and phase%10==0:
   self.purchase_limit=limit
  for cid,quant in parts.items():
   rows=self.templates[cid]
   j=cid.split('/')[2]
   def share(t):
    a=account(t)
    return limit.get(a,1)*self.material.get((j,a),1) if stage=='essential' else limit.get(a,1)
   funded=[int(v*share(t)) for t,v in zip(rows,quant)]
   if quant!=funded:
    self.alloc[cid]=funded
    result[cid]=sum(funded)
  for j,group in by.items():
   for p,v in group.items():
    trace.append(dict(kind=stage,month=self.month,phase=phase,j=j,account=p,request=v,shared_request=total[p],balance=available[p],ratio=float(limit[p])))
  return result,limit
 def materials(self,full,opening,kind,goods,plan):
  self.material={}
  for (i,j),vs in full.items():
   if i not in goods or kind(i,j)!='T2':continue
   needed=sum(vs)
   if not needed or opening[i,j]>=needed:continue
   for p in self.weights[j]:
    a=j if p=='NFC' else p
    if self.purchase_limit.get(a,1)==1:continue
    # Existing industry stores cover a common fraction. Only the shortfall needs finance.
    cover=Fraction(opening[i,j],needed)
    key=j,a
    self.material[key]=min(self.material.get(key,1),cover+(1-cover)*self.purchase_limit[a])
 def operations(self,plan,limit,phase):
  self.rows={}
  for j,n in plan.items():
   original=spread(n,self.weights[j])
   self.rows[j]={}
   for p,v in original.items():
    a=j if p=='NFC' else p
    u=int(v*limit.get(a,1)*self.material.get((j,a),1))
    import npk
    if npk.active and p==npk.P:
     u=min(u,v*npk.active['real']//npk.BASE)
    self.rows[j][p]=u
    trace.append(dict(kind='activity',month=self.month,phase=phase,j=j,account=a,owner=p,plan=v,feasible=u))
  return {j:sum(v.values()) for j,v in self.rows.items()}
 def finish(self,output,phase):
  for j,w in self.rows.items():
   assert output[j]<=sum(w.values())
   actual=spread(output[j],w)
   assert sum(actual.values())==output[j]
   for p,n in actual.items():
    assert n<=w[p]
    trace.append(dict(kind='output',month=self.month,phase=phase,j=j,owner=p,actual=n))
