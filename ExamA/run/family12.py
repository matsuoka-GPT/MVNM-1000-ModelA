"""Seed 42 opening reclassification. No transaction or borrowing at time zero."""
from engine import *
from copy import deepcopy
import labor_policy as lp
from simulate import digest
import hashlib
from functools import lru_cache

def emit(name,rows):
 with (out/(name+'.csv')).open('w',encoding='utf-8-sig',newline='') as h:
  w=csv.DictWriter(h,rows[0]);w.writeheader();w.writerows(rows)
def prepare(a,folder):
 global out,ratio,extra
 out=folder
 s=lp.setup();pop=s['pop'];jobs=s['initial_jobs'];pool=s['pools']
 old=deepcopy(jobs);before=deepcopy(pop)
 pairs=readfile(Path('swaps.csv'))
 family={'758':'12'}
 for row in pairs:
  x,y=row['possible_helper'],row['paid_worker_keeps_job']
  assert jobs[y][1]=='NFC' and pop[x]['age_group']==pop[y]['age_group']
  assert (pop[x]['household'],pop[y]['household'])==(row['origin'],row['target'])
  pop[x]['household'],pop[y]['household']=pop[y]['household'],pop[x]['household']
  family[x]=row['anchor']
 for p,b in family.items():
  assert pop[p]==pop[b] and pop[p]['initial_role']=='other_employed'
 keep=set(family)|set(family.values())
 assert len(keep)==26
 contract={};ratio={};extra={};transfer=[];roster=[]
 for f,n in zip(F,[4,1,1,0,2,0,4]):
  def ids(k):return {p:1 for p,j in old.items() if j==[f,k]}
  owners=[p for p,r in pop.items() if r.get('industry')==f]
  candidates=sorted((p for p in owners if p not in keep),key=lambda p:(int(p)*373)%1009)
  assert len(candidates)>=n
  wage=s['wages'];base=pool[f]['NFC'];hh=pool[f].pop('HH')
  for k in ('NFC','HH'):contract.update(spread(wage[f,k],ids(k)))
  for p in ids('HH'):jobs[p]=[f,'NFC']
  for p in candidates[:n]:
   jobs[p]=[f,'NFC'];pop[p]['initial_role']='employee';del pop[p]['industry']
   contract[p]=round(Fraction(wage[f,'NFC'],base))
  pool[f]['NFC']+=hh+n;s['other'][f]-=n
  ratio[f]=Fraction(hh+n,hh+len(owners))
  extra[f]=dict(n=n,base=base,wages=sum(contract[p] for p in candidates[:n]))
  wage[f,'NFC']+=wage.pop((f,'HH'))+extra[f]['wages']
  for p in list(ids('HH'))+owners:
   role='NFC' if p in jobs else 'family' if p in family else 'owner'
   roster.append(dict(person=p,industry=f,old=before[p]['household'],new=pop[p]['household'],prior='HH contract' if p in old else 'other',role=role,owner=family.get(p,p if role=='owner' else ''),wage=contract.get(p,0)))
  transfer.append(dict(f=f,old_other=len(owners),prior_contract=hh,new_contract=n,owners=sum(r['industry']==f and r['role']=='owner' for r in roster),family=sum(r['industry']==f and r['role']=='family' for r in roster),moved_share=str(ratio[f]),nfc_before=base,nfc_after=pool[f]['NFC'],extra_wages=extra[f]['wages']))
 assert Counter(r['role'] for r in roster)==dict(owner=32,family=13,NFC=51)
 assert all(jobs[p]==j for p,j in old.items() if j[1]!='HH')
 assert len(jobs)==456 and sum(s['other'].values())==45
 s['contract']=contract;s['reference_pay']=sum(s['wages'].values())
 ref=Counter()
 for f in F:
  for k in pool[f]:
   for p,v in spread(s['wages'][f,k],lp.pay_weights(jobs,f,k)).items():ref[pop[p]['household']]+=v
 s['reference_contract']=dict.fromkeys(s['sizes'],0)|dict(ref)
 emit('transition',roster);emit('sectors',transfer)
 emit('swapped',[dict(person=p,old=r['household'],new=pop[p]['household'],age=18+int(p)%47,contract=contract.get(p,0)) for p,r in before.items() if r['household']!=pop[p]['household']])
 rebase(a)
def rebase(a):
 st=a['state'];bs=st['balance_sheet']
 assert digest(st)==a['state_sha256']
 def amount(k):return next(val(r) for r in bs if r['sector']=='HH' and r['item']==k)
 # Reserve housing, land and unclassified natural assets. Use non-residential CFC weights.
 dep=Counter()
 for t in ref('monthly_transaction_plan'):
  if t['payer']=='HH' and t['gdp_component']=='cfc' and t['buying_industry']!='F3':dep[t['buying_industry']]+=val(t)
 share=sum(dep[f]*ratio[f] for f in dep)/sum(dep.values())
 changes={k:round(amount(k)*(ratio['F0'] if k=='biological_resources' else share)) for k in ('equipment','buildings_structures','intellectual_property','biological_resources')}
 inv=st['inventory']
 # Allocate household inventory by existing positive industry inventory weights, move in both ledgers.
 add=spread(amount('inventory'),{i:r['closing_units'] for i,r in enumerate(inv)})
 changes['inventory']=0
 for i,r in enumerate(inv):
  n=round(add[i]*ratio[r['industry']]);changes['inventory']+=n
  r['closing_units']+=n;r['closing_cost_yen']+=n
 changes['net_worth']=sum(changes.values())
 rows=[]
 for r in bs:
  k=r['item'];n=changes.get(k,0)*{'HH':-1,'NFC':1}.get(r['sector'],0)
  rows.append(dict(sector=r['sector'],side=r['side'],item=k,old=val(r),delta=n,new=val(r)+n))
  if n:r['amount_yen']=str(val(r)+n)
 emit('opening',rows)
 a['state_sha256']=digest(st)

def shift(rows):
 outrows=deepcopy(rows)
 def key(t):return (t['io_cell'],t['item'],t['payer'],t['recipient'],t.get('owner_cost',''))
 index={key(t):t for t in outrows}
 def move(t,k,n):
  if not n:return
  u=index[k];assert u is not t
  t['amount_yen']=val(t)-n;u['amount_yen']=val(u)+n
 burden=Counter()
 for t in outrows:
  cell,item,p,r,owner=key(t);f=t['buying_industry']
  if p!='HH' or not f or owner:continue
  if cell.startswith(('D/','M/')) or t['gdp_component']=='domestic_tax':
   move(t,(cell,item,'NFC',r,''),round(val(t)*ratio[f]))
  elif item in lp.COMP:
   k=(cell,item,'NFC',r,'');u=index[k]
   more=extra[f]['wages'] if item=='wage' else round(Fraction(val(u)*extra[f]['n'],extra[f]['base']))
   burden[f]+=more;move(t,k,val(t));u['amount_yen']=val(u)+more
  elif t['gdp_component'] in ('cfc','operating_surplus','other_va') and f!='F3':
   dest='io_operating_surplus' if item=='mixed_income' else item
   move(t,(cell,dest,'NFC','NFC',''),round(val(t)*ratio[f]))
 for t in outrows:
  cell,item,p,r,owner=key(t);f=t['supply_industry']
  if item=='io_operating_surplus' and p=='NFC':t['amount_yen']=val(t)-burden[t['buying_industry']]
  if r!='HH':continue
  if item=='production_subsidy':move(t,(cell,item,p,'NFC',''),round(val(t)*ratio[t['buying_industry']]))
  if f and cell.startswith(('D/','Y/')) and item!='imputed_rent':
   move(t,(cell,item,p,'NFC',owner),round(val(t)*ratio[f]))
 assert sum(map(val,rows))==sum(map(val,outrows))
 return [t for t in outrows if not(t['payer']=='HH' and t['item'] in lp.COMP)]
@lru_cache(None)
def plan():
 import attribe,attribf,beneficiary
 base=attribf.split(attribe.split(beneficiary.split(ref('monthly_transaction_plan'))))
 new=shift(base)
 for t,r in zip([x for x in new if x['tx_id'] in ('R00631','R00632')],[x for x in base if x['tx_id'] in ('R00631','R00632')]):
  assert t['tx_id']==r['tx_id'];t['pre12']=val(r)
 after={r['tx_id']:val(r) for r in new}
 emit('flows',[dict(id=t['tx_id'],item=t['item'],payer=t['payer'],recipient=t['recipient'],supply=t['supply_industry'],buyer=t['buying_industry'],cell=t['io_cell'],old=val(t),new=after.get(t['tx_id'],0),owner=t.get('owner_cost','')) for t in base])
 return new
def final_parts(qty,ts):
 # Allocate the original home service first, then move only market output.
 w=apportion(qty,[abs(t.get('pre12',val(t))) for t in ts])
 if any('pre12' in t for t in ts):
  keys=[t['tx_id'] for t in ts]
  i,j=keys.index('R00632'),keys.index('R00631')
  n=round(w[i]*ratio['F3']);w[i]-=n;w[j]+=n
 return w
