"""Owner-level adapter for existing F2 orders, household wallets and bank contracts."""
from fractions import Fraction as Q
from collections import Counter
import numpy as np
import sync6
import home_g as hg, credit_policy as cp
from engine import spread,quarter
from price_policy import invoice,quantity
import rev_order as hh

def init(settings):
 global cfg
 cfg=settings
 a=hh.A
 a['scale23']=a['house'].copy()
 ix=np.flatnonzero(a['owner'])
 assert len(ix)==348 and all(a['scale23'][ix]>0)
 ids=np.random.default_rng(cfg['seed']).permutation(ix)
 for k in 'age23 since23 kind23 born23 left23 work23 spent23 home_due income23 bills23 advance26 price24 reserve24 route24 start24 idle24 units24 debt24'.split():a[k]=hh.vector()
 a['age23'][ids]=(2*np.arange(len(ids))+1)*cfg['span']//(2*len(ids))
 a['since23']=a['age23']%cfg['repair']
 a['income23']=a['income'].copy()
 hg.projects=True

def event(age,since,kind,spent):
 if age>=cfg['rebuild'] and kind!=2 and not spent:return 2
 return kind or int(since>=cfg['repair'])

def review(c,groups,m,s):
 x=hg.active;a=hh.A
 g=next(r for r in groups if r['borrower']=='HH')
 due=a['overdue']+hh.share(g['scheduled']-sum(a['overdue']),a['bank']-a['overdue'])
 due+=hh.share(g['interest'],a['bank'])+hh.share(x['ofi_interest'],a['ofi'])
 past=sum((v for k,v in hh.prior.items() if not hh.templates[k].get('biz')),hh.vector())
 late=a['late']>0
 for r in c.setdefault('homes',[]):
  i=r['idx'];due[i]+=sum(cp.dues(r,m))+r['unpaid_interest_yen']
  if r['missed_months']:late[i]=True
 # The planned consumption already covers the corresponding living allowance.
 reserved=np.maximum(hh.want,a['life'])+past+due+a['bills23']
 free=np.maximum(0,a['cash']+a['demand']-reserved)
 rows=[]
 for i in map(int,np.flatnonzero(a['owner'])):
  age=int(a['age23'][i]);before=int(a['kind23'][i])
  k=event(age,int(a['since23'][i]),before,int(a['spent23'][i] or a['start24'][i] or a['work23'][i] or a['debt24'][i]))
  if not k:continue
  if before!=k:
   a['born23'][i]=m;a['kind23'][i]=k
   a['left23'][i]=round(Q(int(a['scale23'][i])*cfg['repair_pct' if k==1 else 'rebuild_pct'],100))
  u=int(a['left23'][i]);price=invoice(u,Q(x['index23']))
  own=max(0,int(free[i])-8);income=int(a['income23'][i]);life=int(a['life'][i])
  z=hg.screen(price,own,income,life,int(due[i]),0,s['band'],Q(x['rate']),240,Q(4,5),Q(1,2))
  cause=''
  if z['need']:
   if late[i] or hh.minor[i]:cause='arrears_or_minor';z['eligible']=0
   elif s['band']!='normal':cause='bank_stop'
   elif z['capacity']<z['need']:cause='service'
   elif z['collateral']<z['need']:cause='ltv'
  route='external'
  if not z['need'] and hh.weights[2][i]:route='self'
  elif not z['need'] and (i+int(a['born23'][i]))%9==0:route='builder'
  rows.append(dict(idx=i,id=str(a['id'][i]),project=f"{i}-{a['born23'][i]}",kind=k,age=age,new=int(before!=k),
   initial=int(m==1 and k==2),merged=int(before==1 and k==2),left=u,price=price,own=own,service=int(due[i]),
   income=income,bar25=bool(late[i] or hh.minor[i]),reason=cause,route=route,units=0,paid=0,capital=0,repair=0,draw=0,loan='',**z))
 x.update(capital23=s['capital_limit_yen'],liq23=s['liquidity_limit_yen'],jobs=rows,own=int(sum(free)),ticket=0,legacy_due=g['scheduled']+g['interest']+x['ofi_interest'],
  new_due=sum(sum(cp.dues(r,m))+r['unpaid_interest_yen'] for r in c['homes']),legacy_stock=g['opening'],band=s['band'],draw=0,paid=0,ordered=0,
  **{key:sum(r[key] for r in rows) for key in ('need','head','capacity','collateral','application','eligible')})
 u=int(sum(a['reserve24']))
 x.update(open24=u,free24=max(0,s['credit_capacity_yen']-u),old24=min(u,s['credit_capacity_yen']))
 for r in rows:
  i=r['idx'];existing=int(a['start24'][i]);stopped=int(a['debt24'][i])>0
  r.update(raw_eligible=r['eligible'] if not existing and not stopped else 0,start=existing,blocked=stopped,booked=0,received=0,released=0,stop=0,ready=0,
   old_claim=int(a['spent23'][i]) if existing else 0,opening26=int(a['advance26'][i]),advance=0,offset=0,loss=0,waiver=0,refund=0,cause='',reserved=int(a['reserve24'][i]))
  if existing or stopped:
   r.update(price=int(a['price24'][i]),route=routes[a['route24'][i]],application=0,eligible=0,need=0,reason='settlement' if stopped else '')
  elif r['eligible']!=r['need']:r['eligible']=0
  r['candidate']=int(not existing and not stopped and r['eligible']==r['need'])
  if i in sync6.reject26 and not existing:
   r.update(candidate=0,eligible=0,reason='deposit_failed')
  r['approved']=0
 for k in ('application','eligible','need'):x[k]=sum(r[k] for r in rows)
 return x['eligible']

def order(ts,w):
 x=hg.active
 if 'part' not in x:
  x['part']=0
 for j,t in enumerate(ts):
  if t['tx_id'] in ('R00607','R00608'):
   external=t['tx_id']=='R00607'
   w[j]=quarter(sum(r['offer'] for r in x['jobs'] if r['ready'] and (r['route']=='external')==external),x['part'])
   x['ordered']+=w[j]
 x['part']+=1
 return sum(w)

def deliver(units,n,external,tx,t,cash,phase):
 x=hg.active;a=hh.A
 jobs={r['idx']:r for r in x['jobs'] if r['ready'] and (r['route']=='external')==external}
 parts=spread(units,{i:r['offer']-r['units'] for i,r in jobs.items()})
 money={i:progress(jobs[i]['price'],jobs[i]['size'],jobs[i]['left']-jobs[i]['units'],u) for i,u in parts.items()}
 n=sum(money.values())
 expense=real=0
 for i,u in parts.items():
  if not u:continue
  r=jobs[i];v=money[i]
  off=min(v,int(a['advance26'][i]))
  a['advance26'][i]-=off
  r['offset']+=off
  r['units']+=u;r['paid']+=v
  assert r['units']<=r['left']
  cap=v
  if r['kind']==1:
   old=int(a['spent23'][i])+r['paid']-v
   cap=(old+v)*cfg['capital_pct']//100-old*cfg['capital_pct']//100
   real+=u-u*cfg['capital_pct']//100
  expense+=v-cap;r['capital']+=cap;r['repair']+=v-cap
 return (expense,real),n

def classify(tx,stats,industry):
 # Same delivered service; remove the repair portion from final demand.
 for t in list(tx):
  if 'repair23' not in t:continue
  n,u=t['repair23']
  if not n:continue
  if n==t['amount_yen']:u=t['reference_units']
  t['amount_yen']-=n;t['reference_units']-=u
  tx.append(dict(t,tx_id='R23-'+t['tx_id'],item='major_repair',category='current',io_cell='D/F2/F3',
                 buying_industry='F3',amount_yen=n,reference_units=u,gdp_component='intermediate'))
  industry['F2']['final_sold']-=u;industry['F3']['used']+=u
  stats['final']-=u;stats['private_gfcf_incl_housing']-=u


 # Assign the total offset to financial legs only, after repair splitting.
 offset=sum(r['offset'] for r in hg.active['jobs'] if r['route']=='external')
 for t in tx:
  if t.get('arrears_instrument')=='construction_due' and t['settlement']=='accrual':
   t['offset26']=min(t['amount_yen'],offset);offset-=t['offset26']
 assert not offset

def issue(c,m):
 x=hg.active
 x['schedule']=[]
def payments(tx,m,bal,spend,preview,credit):
 import copy
 x=hg.active
 source=copy.deepcopy(credit['homes']) if preview else credit['homes']
 for r in source:
  i=r['idx']
  def post(f,n,mode,tag):
   if not n:return
   if mode!='credit_interest_accrued':
    payment=hh.vector();payment[i]=n
    assert spend(mode,payment)[i]==n
   if not preview:
    t=cp.credit_tx(tx[0],len(tx),'',n,mode,tag,66)
    t.update(tx_id='HS-'+tag+'-'+mode,payer='HH',recipient='BANK')
    tx.append(t)
  lines=cp.service({'loans':[r]},lambda f:int(bal[i]),m,post)
  if not preview:x['schedule'].extend(lines)

def purchase(bal,spend,get,firm,D):
 a=hh.A;x=hg.active
 for r in x['jobs']:
  i=r['idx'];k=r['route']
  D['cost23'][i]=r['repair']
  D['housing' if k=='external' else 'memo23'][i]=r['capital']
  if k=='self':D['self_build'][i]=r['paid']

def assets(ledger):
 a=hh.A;d=hh.D
 cap=d['housing']+d['memo23']
 opening=a['house'].copy()
 n=hh.total(opening+cap)-ledger.b['HH','nonfinancial_asset:housing']
 active=opening-a['work23']
 assert 0<=n<=sum(active)
 dep=hh.share(n,active)
 d['house_cfc']=dep
 a['house']=opening-dep+cap
 a['age23']+=a['owner'];a['since23']+=a['owner']
 for r in hg.active['jobs']:
  i=r['idx'];k=r['kind']
  a['left23'][i]-=r['units'];a['spent23'][i]+=r['paid'];a['work23'][i]+=r['capital']
  if r['stop']:
   a['spent23'][i]=0;a['born23'][i]=hg.active['month']+1
  r['remaining']=int(a['left23'][i]);r['wip']=int(a['work23'][i])
  assert r['remaining']>=0
  r['own_used']=r['advance']+r['received']-r['draw']
  if r['closed']:
   if k==2:
    d['retire23'][i]=active[i]-dep[i]
    a['house'][i]-=d['retire23'][i];a['age23'][i]=0
   a['since23'][i]=a['kind23'][i]=a['work23'][i]=a['spent23'][i]=0
   r['status']='complete'
  elif r['stop']:r['status']='cancelled'
  elif not r['remaining']:r['status']='handover_wait'
  elif r['paid']:r['status']='building'
  elif r['end_due']:r['status']='cancel_due'
  elif r['end_start'] or a['spent23'][i]:r['status']='paused'
  else:r['status']='deferred'
  if not r['paid'] and r['ready'] and not r['reason'] and not r['closed']:r['reason']='supply'
  r.update(retired=int(d['retire23'][i]),closing=int(a['house'][i]),closing_wip=int(a['work23'][i]))
 loss=hh.total(d['retire23'])
 ledger.retired23=loss
 if loss:ledger.post('retirement23',[('HH','nonfinancial_asset:housing',-loss),('HH','equity:net_worth',loss)])
 assert np.array_equal(opening+cap-dep-d['retire23'],a['house'])
 assert min(a['house']-a['work23'])>=0
 a['income23']=d['wage']+d['internal_wage']+d['benefits']+d['received']
 a['bills23']=d['tax']+d['social']+d['maintenance_bill']+d['levy_bill']


routes=('external','builder','self')
def progress(price,size,left,u):
 assert 0<=u<=left<=size
 return price*(size-left+u)//size-price*(size-left)//size

def queue(x):
 return sorted(x['jobs'],key=lambda r:(not r['start'],r['start'] or hh.A['born23'][r['idx']],r['idx']))

def forecast(op,credit=None):
 x=hg.active;plan=x['plan24'];base=x['base24']
 # Last observed non-housing use competes with outstanding orders.
 other=x['other24'] if x['other24'] is not None else max(0,base-x['base_house'])
 demand=sum(r['left'] for r in x['jobs'] if r['candidate'] or r['start'])
 room=min(plan,x['cap24'])*demand//max(1,demand+other)
 costs=x['io24']*plan//max(1,base)+x['wages24']
 nonhome=max(0,op-costs*room//max(1,plan))
 x.update(space24=room,cost24=costs,ordinary24=op,nonhome24=nonhome)
 total=bid=relief=external_units=0
 for r in queue(x):
  r['slot']=0
  if not room or not(r['candidate'] or r['start']):continue
  u=min(room,r['left']);room-=u
  r['slot']=u;bid+=r['eligible']
  if r['route']=='external':
   external_units+=u
   cost=(r['left']*costs+max(plan,1)-1)//max(1,plan)
   cover=0 if r['start'] else min(cost,r['price']-r['need'])
   total+=cost-cover
   relief+=min(cover,u*costs//max(1,plan))
 x['bid24']=bid+sum(sync6.bids25.values())
 x['eligible']=sum(r['raw_eligible'] for r in x['jobs'])
 nonhome=max(0,op-costs*external_units//max(1,plan))
 # Prior refunds compete for ordinary working funds at the next review.
 refunds=sum(t['balance'] for t in (credit or {}).get('refunds26',[]) if t['route']=='external')
 nonhome+=refunds
 op+=refunds
 x['nonhome24']=nonhome
 x['ordinary24']=max(nonhome,op-relief)
 x['gross26']=op
 return max(x['ordinary24'],nonhome+total)

def admit(q,dec,eligible):
 x=hg.active;a=hh.A
 w=next(r for r in dec if r['industry']=='F2' and r['purpose']=='working')
 funds=w['own_after_debt_yen']+q['F2','working']
 plan=x['plan24'];basis=max(1,x['base24'])
 # Retain the benchmark share for work outside owner renewal.
 available=min(plan,x['cap24'])
 room=x['space24']
 costs=max(1,x['cost24'])
 nonhome=x['nonhome24']
 budget=max(0,funds-nonhome)
 internal=max(0,int(a['firm'][2])-int(hh.reserve[2]))
 x.update(space24=room,work24=budget,biz24=internal,quoted24=q['HH','housing'])
 key=('HH','housing')
 weights={r['idx']:r['eligible'] if r['slot'] else 0 for r in x['jobs']}
 weights.update({-i-1:v for i,v in sync6.bids25.items()})
 split=spread(q[key],weights)
 for r in x['jobs']:r['extra_quote']=split.get(-r['idx']-1,0)
 used=relief=0
 for r in sorted(x['jobs'],key=lambda r:(not r['start'],r['start'] or a['born23'][r['idx']],r['idx'])):
  i=r['idx'];new=not r['start'];external=r['route']=='external'
  r.update(offer=0,size=r['left'] if new else int(a['units24'][i]),quote=split[i])
  if r['blocked'] or new and not r['candidate']:continue
  if not r['slot']:r['reason']='builder_capacity';continue
  if new and split[i]!=r['need']:
   r['reason']='reserved_limit' if x['open24'] else 'capital' if x['capital23']<=x['liq23'] else 'liquidity'
   continue
  if not room:r['reason']='builder_capacity';continue
  cap=budget if external else internal
  # Fully cover remaining cost before a new start. Existing orders can proceed partially.
  size=r['left'];cost=(size*costs+max(plan,1)-1)//max(plan,1)
  r['estimate']=cost
  advance=r['price']-r['need'] if new and r['route']!='self' else 0
  cap+=advance
  if new and cost>cap or cap*plan<costs:r['reason']='builder_funds';continue
  u=min(room,size,cap*plan//costs)
  use=cost if new else (u*costs+plan-1)//plan
  use=max(0,use-advance)
  if external:
   budget-=use;used+=use;relief+=min(advance,u*costs//max(1,plan))
  else:internal-=use
  room-=u
  r.update(ready=1,offer=u,reason='')
  r['advance']=advance
 wk=('F2','working')
 exact=nonhome+used
 x['ordinary24']=max(nonhome,x['gross26']-relief)
 original_quota=q[wk]
 q[wk]=min(q[wk],max(0,exact-w['own_after_debt_yen']))
 x['required24']=exact
 x['released_quote']=x['quoted24']-sum(r['need'] for r in x['jobs'] if r['ready'])
 w['paired_reduction']=original_quota-q[wk]
 x['approved']=q[key]=sum(r['need'] for r in x['jobs'] if r['ready'])

def extra25(r,x,own,base,can_draw):
 gap=max(0,r['price']-base-own)
 r.update(available25=own,base25=base,ask25=gap,able25=0,add25=0,why25='')
 if not gap:return 0
 z=hg.screen(r['price'],own,r['income'],int(hh.A['life'][r['idx']]),r['service'],0,x['band'],Q(x['rate']),240,Q(4,5),Q(1,2))
 able=0 if r['bar25'] else max(0,z['eligible']-base)
 r.update(cap25=z['capacity'],ltv25=z['collateral'],able25=able)
 if r['bar25']:why='arrears_or_minor'
 elif x['band']!='normal':why='bank_stop'
 elif z['capacity']<base+gap:why='service'
 elif z['collateral']<base+gap:why='ltv'
 elif not can_draw:why='existing_limit'
 else:
  assert able==gap
  sync6.actual25[r['idx']]=gap
  why='pool' if r['extra_quote']!=gap else ''
 r['why25']=why
 if not why:r['add25']=gap
 return r['add25']

def entry26(tx,item,m,r,n,mode,**kw):
 if not n:return
 t=dict(tx[0],tx_id=f"{item}-{m}-{r['project']}",reference_tx_id='R00607',settlement=mode,
        category='financial',item=item,payer='NFC',recipient='HH',instrument='',phase=67,amount_yen=int(n),
        supply_industry='',buying_industry='F2',io_cell='',gdp_component='',tax_treatment='')
 t.update(kw);tx.append(t)

def prepay(tx,cash,wallet,m):
 a=hh.A
 for r in hg.active['jobs']:
  n=r['advance']
  if not n:continue
  i=r['idx']
  assert not r['start'] and r['ready'] and n<=r['own'] and not a['advance26'][i]
  a['advance26'][i]=n
  if r['route']=='external':
   assert cash['HH']>=n
   cash['HH']-=n;cash['NFC']+=n;wallet.balance['F2']+=n
   entry26(tx,'prepayment26',m,r,n,'cash',payer='HH',recipient='NFC',supply_industry='F2',buying_industry='',
           instrument='construction_advance',phase=2)

def down26(bal,spend,firm,d):
 for r in hg.active['jobs']:
  i=r['idx'];n=r['advance']
  if not n:continue
  if bal[i]<n:
   sync6.reject26.add(i);raise sync6.Retry(sync6.hints)
  d['deposit26'][i]=n
  if r['route']=='builder':firm[2]+=n;d['builder_prepaid26'][2]+=n
 assert np.array_equal(spend('prepaid26',d['deposit26']),d['deposit26'])

def cancel26(a,r,c,tx,m,w,cause):
 assert cause in ('contractor','household')
 i=r['idx'];external=r['route']=='external'
 pre=0 if r['route']=='self' else r['price']-int(a['reserve24'][i])
 u=max(0,pre-w);y=max(0,w-pre);x=pre-u
 assert u==a['advance26'][i]
 fault=cause=='contractor'
 refund=pre if fault else u
 r.update(stop=1,reason=cause,cause=cause,released=int(a['reserve24'][i]),refund=refund,
          loss=w if fault else 0,waiver=y if fault else 0,reverse26=x if fault else 0)
 if external:
  entry26(tx,'reclass26',m,r,u,'financial',reclass26=True)
  if fault:
   entry26(tx,'capital_transfer26',m,r,w,'accrual',category='capital',arrears_instrument='construction_refund')
   entry26(tx,'waiver26',m,r,y,'financial',waive26=True)
 if refund:
  c.setdefault('refunds26',[]).append(dict(project=r['project'],idx=i,route=r['route'],balance=refund,month=m))
 a['advance26'][i]=0
 a['debt24'][i]=0 if fault else y

def repayments26(c,tx,m,wallet,firm,get,x):
 x['returns26']=[]
 for z in c.setdefault('refunds26',[]):
  external=z['route']=='external'
  room=wallet.usable('F2') if external else int(firm[2])
  n=min(z['balance'],max(0,int(room)))
  z['balance']-=n
  x['returns26'].append(dict(z,paid=n))
  if not n:continue
  if external:
   wallet.balance['F2']-=n;wallet.low['F2']=min(wallet.low['F2'],wallet.balance['F2'])
   entry26(tx,'refund26',m,z,n,'arrears_payment',arrears_instrument='construction_refund')
  else:firm[2]-=n
  v=hh.vector();v[z['idx']]=n;get('refund26',v)
 c['refunds26']=[z for z in c['refunds26'] if z['balance']]

def close24(ex,tx,bal,spend,get,firm,d,m,late):
 a=hh.A;x=hg.active;c=ex['credit_state'];bank=ex['credit_bank']
 room=x['old24'];funds=np.maximum(0,bal-np.maximum(late,d['pre_gap']))
 for r in sorted(x['jobs'],key=lambda z:(not z['start'],z['start'],z['idx'])):
  i=r['idx'];ext=r['route']=='external';own=r['route']=='self'
  r['closed']=0
  if not r['start'] and r['ready']:
   a['price24'][i]=r['price'];a['units24'][i]=r['size']
   a['start24'][i]=m;a['reserve24'][i]=r['need']
   a['route24'][i]=routes.index(r['route'])

   r.update(booked=1,approved=r['need'])
  started=int(a['start24'][i]);amount=0
  remaining=r['left']-r['units']
  reserved=int(a['reserve24'][i])
  if started:
   a['idle24'][i]=0 if r['units'] else a['idle24'][i]+1
   r['review']=int(a['idle24'][i]>=cfg['review_months'])
   due=r['old_claim']+r['paid']
   if not remaining:
    assert due==r['price'] and not a['advance26'][i]
    prepaid=0 if own else r['price']-reserved
    due-=prepaid
    add=0
    if not own and 'bar25' in r:
     add=extra25(r,x,prepaid+int(funds[i]),reserved,started==m or reserved<=room)
     r['application']+=r['ask25'];r['eligible']+=r['able25'];r['raw_eligible']+=r['able25']
     x['application']+=r['ask25'];x['eligible']+=r['able25']
    if not own and funds[i]+add+reserved<due:r['reason']='closing_cash'
    elif started<m and reserved>room:r['reason']='closing_bank'
    else:
     amount=0 if own else due
     if started<m:room-=reserved
     r['closed']=1
     reserved+=add;r['approved']+=add
     if reserved:
      tag=f"H{m:04d}-{i}"
      tx.append(dict(cp.credit_tx(tx[0],len(tx),'',reserved,'credit_draw',tag,67),tx_id='DRAW'+tag,recipient='HH'))
      d['loan23'][i]=reserved;r.update(draw=reserved,loan=tag)
      x['draw']+=reserved
      z=dict(loan_id=tag,borrower='HH',lender='BANK',purpose='housing',industry='HH',
       issued_month=m,issued_yen=reserved,principal_yen=reserved,term_months=240,monthly_rate=x['rate'],
       unpaid_interest_yen=0,delinquent_principal_yen=0,missed_months=0,idx=i,owner_id=r['id'],project=r['project'])
      c['homes'].append(z)
      x['schedule'].extend(cp.service({'loans':[z]},lambda f:0,m,lambda *args:None))
   elif r['review'] and not own and r['reason'] in ('builder_funds','builder_capacity'):
    cancel26(a,r,c,tx,m,due,'contractor')
   if r['closed'] or r['stop']:
    for k in 'price24 units24 start24 idle24 advance26 reserve24'.split():a[k][i]=0
  if a['debt24'][i]:
   amount=min(int(funds[i]),int(a['debt24'][i]))
   a['debt24'][i]-=amount
  r.update(received=amount,end_due=int(a['debt24'][i]),end_advance=int(a['advance26'][i]),end_limit=int(a['reserve24'][i]),idle=int(a['idle24'][i]),end_start=int(a['start24'][i]))
  if amount:
   if ext:
    d['external23'][i]=amount
    t=dict(tx[0],tx_id=f'COL{m}-{i}',reference_tx_id='R00607',settlement='arrears_payment',arrears_instrument='construction_due',
     category='financial',item='construction_collection',payer='HH',recipient='NFC',instrument='',phase=67,amount_yen=amount,
     supply_industry='F2',buying_industry='',io_cell='',gdp_component='',tax_treatment='')
    tx.append(t);ex['wallet'].balance['F2']+=amount
   else:d['builder_paid'][i]=amount
 get('fund23',d['loan23'])
 for k in ('external23','builder_paid'):
  assert np.array_equal(spend('paid24',d[k]),d[k])
 d['builder_in'][2]=sum(d['builder_paid']);firm[2]+=d['builder_in'][2]
 x['approved']=sum(r['approved'] for r in x['jobs'])
 x['release24']=sum(r['released'] for r in x['jobs'])
 x['end24']=int(sum(a['reserve24']))
 x['paid']=int(sum(d['external23']))
 d['contract_due']=a['debt24'].copy()
 repayments26(c,tx,m,ex['wallet'],firm,get,x)
 d['builder_return26'][2]=sum(z['paid'] for z in x['returns26'] if z['route']=='builder')
 bank.update(hh_draw=x['draw'],hh_approved=x['approved'])
 assert x['open24']+x['approved']-x['draw']-x['release24']==x['end24']
 assert x['nfc']+x['approved']<=x['free24'] and x['nfc']+x['draw']<=x['limit']

