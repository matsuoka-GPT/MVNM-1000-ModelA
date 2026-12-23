"""Domestic primary subscription. Maturity is an absolute month."""
from engine import spread,val,Ledger,roll
from pathlib import Path
import json
from copy import deepcopy
import treasury
split=False
forecast=True
rate=0
mode='C0'
cfg=json.loads(Path(__file__).with_name('sovereign.json').read_bytes())
from fractions import Fraction
def coupon_fields():
 if 'annual_coupon' not in cfg:return {}
 c=cfg['annual_coupon']
 if not isinstance(c,str) or Fraction(c)<0:raise ValueError('annual_coupon')
 return dict(coupon=c)

def opening_rates(rows):
 rates={}
 for r in rows:
  if r['source']=='opening':continue
  key=r['holder'],r['coupon']
  rates[key]=rates.get(key,0)+r['principal']
 return rates

def interest(payment,base,stock,holder,rates):
 # One floor per holder, including the proxy pool.
 value=Fraction(payment,base) if base else Fraction()
 total=value*stock
 remainder=stock
 for (h,c),p in rates.items():
  if h==holder:
   remainder-=p
   total+=p*(Fraction(c)/12-value)
 assert remainder>=0
 return int(total)

def group(h,m,n,source):
 return dict(id=f'{source}-{h}-{m}',issuer='G',product='jgb',holder=h,maturity=m,principal=n,source=source,**({} if source=="opening" else coupon_fields()))
def initial(st,m):
 N=cfg['term']
 return [group(h,m+j,v*j//N-v*(j-1)//N,'opening') for (k,h,i),v in st.items()
    if k=='jgb' and i=='G' and h!='G' for j in range(1,N+1)]
def check(book,st):
 rows=book['groups']
 assert len({r['id'] for r in rows})==len(rows)
 for (k,h,i),v in st.items():
  if k=='jgb' and i=='G' and h!='G':
   assert sum(r['principal'] for r in rows if r['holder']==h)==v
 assert all(r['principal']>=0 for r in rows)
def limit(cap,used,R,D,dynamic):
 return max(0,min(cap-used,R-D//20-int(D%20!=0) if dynamic else R//10))
def allocate(rows,m,cash):
 wants={r['id']:r['principal'] for r in rows if r['maturity']<=m}
 return spread(min(cash,sum(wants.values())),wants) if wants else {}
class Desk:
 def __init__(self,state,st,m,bond,cash):
  self.life=mode in ('C2','C4')
  self.dynamic=mode in ('C3','C4')
  self.m=m
  self.cash=cash
  self.bond=bond
  self.used=0
  self.cap=min(cash['BANK']//10,val(bond)) if not self.dynamic else cash['BANK']//10
  self.separate=self.dynamic and cfg.get('separate_refinance',False)
  if self.dynamic:
   percent=cfg.get('monthly_percent',10)
   if percent is not None and (type(percent)!=int or not 0<=percent<=100):raise ValueError('monthly_percent')
   self.cap=None if percent is None else cash['BANK']*percent//100
  self.charged=0
  self.log=[]
  self.rate=[]
  self.rows=[]
  if self.life:
   if 'bonds' in state:
    assert state['bonds']['month']==m-1
    self.rows=deepcopy(state['bonds']['groups'])
   else:
    assert m in (1,65)
    self.rows=initial(st,m-1)
   check(dict(groups=self.rows),st)
  if 'annual_coupon' in cfg:self.open_rates=opening_rates(self.rows)
  self.rolls=list(state.get('bonds',{}).get('rolls',[]))
  self.st=st
  self.history=list(state.get('bonds',{}).get('history',[]))
 def issue(self,need,why,emit,phase=0,ledger=None):
  cash=self.cash
  R=ledger.cash('BANK') if ledger else cash['BANK']
  D=sum(-v for (p,k),v in ledger.b.items() if p=='BANK' and k.startswith(('liability:bank_transaction_deposit','liability:bank_time_deposit'))) if ledger else sum(cash[h] for h in ('HH','NFC','NPISH','ROW','OFI'))+sum(v for (k,h,i),v in self.st.items() if k=='bank_time_deposit' and i=='BANK')
  if joint and not ledger:D=self.live_base()
  refi=why=='refinance'
  if refi:
   due=sum(r['principal'] for r in self.rows if r['maturity']<=self.m)
   if need!=max(0,due-cash['G']) or any(r['purpose']==why for r in self.log):raise ValueError('refinance')
  exempt=refi and self.separate
  room=max(0,R-(D+19)//20) if self.cap is None or exempt else limit(self.cap,self.charged,R,D,self.dynamic)
  capacity=min(room,max(0,cash['BANK']))
  n=min(need,capacity)
  self.charged+=0 if exempt else n
  self.log.append(dict(purpose=why,deposit=cash['G'],need=need,reserves=R,deposit_base=D,cap=self.cap,capacity=capacity,issued=n,cumulative=self.used+n,remaining=None if self.cap is None else self.cap-self.charged,unfunded=need-n,reserves_after=R-n))
  if n:
   assert emit(dict(self.bond,funding_purpose=why,source="C primary, shared gross cap" if not self.separate and self.cap is not None else "C primary"),n,phase,True)==n
   if self.life:self.rows.append(group('BANK',self.m+cfg['term'],n,why))
   self.used+=n
  return n
 def redeem(self,emit):
  if not self.life:return
  if rate:
   first=len(self.rows)
   self.rolls.extend(treasury.extend(self,rate,cfg['term']))
   for row in self.rows[first:]:row.update(coupon_fields())
  due=sum(x['principal'] for x in self.rows if x['maturity']<=self.m)
  refi=self.issue(max(0,due-self.cash['G']),'refinance',emit)
  pays=allocate(self.rows,self.m,self.cash['G'])
  assert refi<=sum(pays.values())<=self.cash['G']
  for r in self.rows:
   n=pays.get(r['id'],0)
   r.update(opening=r['principal'],paid=n,remaining=max(0,r['maturity']-self.m))
   if n:
    t=dict(self.bond,item='jgb_redemption',instrument='',payer='G',recipient=r['holder'],
           settlement='arrears_payment',arrears_instrument='jgb',cohort=r['id'],source='matured jgb',asset_liability_effect='reduce G debt and holder JGB')
    assert emit(t,n,0,True)==n
    r['principal']-=n
   r['overdue']=r['principal'] if r['maturity']<=self.m else 0
  self.history.append(dict(month=self.m,refinance=refi,redeemed=sum(pays.values()),due=due))
 def close(self):
  for r in self.rows:
   r.update(remaining=r['maturity']-self.m if r['maturity']>self.m else 0)
  data={}
  if rate:data['rolls']=self.rolls
  if split:data['budget']=treasury.finish(self)
  return dict(**data,month=self.m,groups=self.rows,history=self.history,requests=self.log,interest=self.rate)

joint=False
events=[]
def base(cash,stocks,converted):
 return sum(cash[p] for p in ('HH','NFC','NPISH','OFI','ROW'))+sum(v for (k,h,i),v in stocks.items() if i=='BANK' and (k=='bank_time_deposit' or (k=='bank_transaction_deposit' and h in ('BANK','G'))))-converted
def eligible(d):
 return sorted((r for r in d.rows if r['holder']=='ROW' and r['principal'] and r['maturity']>d.m and not r.get('overdue')),key=lambda r:(r['maturity'],r['id']))
def transfer(d,n,txid):
 pool=eligible(d)
 if n<=0 or n>sum(r['principal'] for r in pool):raise ValueError('ineligible JGB')
 for r in pool:
  v=min(n,r['principal'])
  r['principal']-=v
  child=dict(r,id=f"sale-{d.m}-{txid}-{r['id']}",original=r.get('original',r['id']),holder='BANK',principal=v,opening=0,paid=0,acquired=d.m)
  d.rows.append(child)
  events.append(dict(type='transfer',txid=txid,parent=r['id'],child=child['id'],amount=v,maturity=r['maturity'],interest_from=d.m+1))
  n-=v
  if not n:break
