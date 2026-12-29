"""Household clearing adapter, called before national posting."""
from i_audit import *
import sync6
import copy
conf=json.loads(Path('i_config.json').read_bytes())
def distributable261(net,j,a,credit):
 if j==2 and 'advance26' in a:
  import renew23
  net-=sum(int(v) for v,k in zip(a['advance26'],a['route24']) if k==renew23.routes.index('builder'))
  net-=sum(z['balance'] for z in credit.get('refunds26',[]) if z['route']=='builder')
 return max(0,int(net))

def share(n,w):
 if not n:return vector()
 return alloc(int(n),w)
def eligible(income,life,service,delay,special):
 return np.where(special|(delay>0),0,np.maximum(0,np.minimum((income*conf['dsr']).astype('int64'),income-life)-service))
policy={}
def init(seed,level=6):
 global stage,rank
 stage=level
 rank=np.random.default_rng(seed).permutation(len(M))
 global A,prior,templates
 A=resume('rev1/book.npz',Path('rev1/book.sha256').read_text()) if seed==42 else prepare(seed,5,'exponential')
 for k in ['late','streak','overdue','short']:A[k]=vector()
 A['initial']=A['bank'].copy()
 prior={};templates={};A['ringfenced']=np.zeros(1,dtype=np.int64)
import os
experiment=os.environ['NEED_MODE']
assert experiment in ('N0','N1','N2')
def desired(raw,life):
 return raw if experiment=='N0' else np.maximum(raw,life)
def install():
 import simulate as sim,activity as ac,engine,home_g as hg
 raw=sim.build_actual;resp=ac.income_multiplier;apply=engine.Ledger.apply
 def currency(self,t):
  if t['settlement']!='hand_to_bank':return apply(self,t)
  n=t['amount_yen'];legs={('currency','HH','CB'):-n,('currency','BANK','CB'):n,('bank_transaction_deposit','HH','BANK'):n}
  self.post(t['tx_id'],[(p,'financial_asset:'+k+' / '+q,v) for (k,p,q),v in legs.items()]+[(q,'liability:'+k+' / '+p,-v) for (k,p,q),v in legs.items()])
  return legs
 engine.Ledger.apply=currency
 def response(*args):
  global plan,want,consumption_wish,raw_income
  if 'n4_actual' in A:
   prior4={k:dict(comparable_income=int(A['n4_actual'][i]),reference=int(A['n4_ref'][i])) for i,k in enumerate(A['id'])}
   h={k:max(Fraction(0),1+Fraction(args[1]['income_response'])*Fraction(v['comparable_income']-v['reference'],max(100000*int(args[2][k]),abs(v['reference'])))) for k,v in prior4.items()}
  else:h=resp(*args)
  x=A['demand']+(A['cash'] if stage>=4 else 0)
  raw_income=np.array([round(159888392*int(n)*h[k]/1000) for k,n in zip(A['id'],A['n'])])
  consumption_wish=desired(raw_income,A["life"])
  want=consumption_wish
  # Authorize from opening resources only. Early benefits enter on receipt.
  if 'debt24' in A:want=np.minimum(want,np.maximum(A['life'],x-A['debt24']))
  want=np.maximum(0,want-A['rent7'])
  plan=np.minimum(np.maximum(0,x-A['rent7']),want)
  return {k:Fraction(int(v)*1000,159888392*int(n)) for k,v,n in zip(A['id'],plan,A['n'])}
 ac.income_multiplier=response
 def review(c,groups,m,s):
  # No identified applicant. Reserve only owner-financed renewal, no credit.
  x=hg.active;c.setdefault('homes',[])
  g=next(g for g in groups if g['borrower']=='HH')
  own=np.maximum(0,A['demand']+(A['cash'] if stage>=4 else 0)-plan-A['life'])*A['owner']*(~minor)
  x.update(own=min(x['cash'],total(own)),ticket=0,legacy_due=g['scheduled']+g['interest']+x['ofi_interest'],new_due=0,legacy_stock=g['opening'],band=s['band'],draw=0,paid=0,ordered=0,need=0,head=0,capacity=0,collateral=0,application=0,eligible=0)
  return 0
 if policy.get('h23'):
  import renew23
  hg.review=renew23.review
 else:hg.review=review
 def wrapped(config,state,m):
  global redeem
  redeem=np.minimum((A['term']*settings['term_fraction']).astype('int64'),np.maximum(0,A['life']-A['cash']-A['demand'])) if release else vector()
  A['term']-=redeem;A['demand']+=redeem
  ans=raw(config,state,m)
  tx=ans[0];extra=ans[-1]
  _,_,persons,_=sim.collect(tx,copy.deepcopy(extra['labor_state']),extra['labor_rows'],extra['labor_counts'],extra['nominal'],ans[4],config['labor'])
  clear(tx,extra,persons,m)
  sync6.finish(tx)
  if policy.get('distribute'):
   before=total(A['firm'])+total(A['demand'])
   for j,w in enumerate(weights):
    available=distributable261(A['firm'][j]-reserve[j]-D['biz_arrears'][j]-D['biz_due'][j],j,A,extra.get('credit_state',{}))
    D['distributed'][j]=available
    D['received']+=share(available,w)
    A['firm'][j]-=available
   A['demand']+=D['received'];D['liquid']+=D['received']
   assert before==total(A['firm'])+total(A['demand'])
  decision_income()
  return ans
 sim.build_actual=wrapped

def acquired(purchase,closing):
 return (purchase>0)&(closing>0)

def gift_room(balance,gap,dues):
 return np.where(dues>0,0,np.maximum(0,balance-gap))

def clear(tx,ex,e,m,preview=False):
 gift=None
 global D,prior
 D=defaultdict(vector);opening=(A['cash'] if stage>=4 else 0)+A['demand'];bal=opening.copy();low=bal.copy()
 firm=A['firm'];D['firm_open']=firm.copy()
 def fin(k,x):
  firm[:]+=x;D['biz_'+k]+=x
 def fout(k,x):
  v=np.minimum(x,firm);firm[:]-=v;D['biz_'+k]+=v
  return v
 owners=firms(e);allowners=sum(owners.values());size=A['n'];wallet=ex['wallet']
 g=next(r for r in ex['book']['groups'] if r['borrower']=='HH')
 assert total(A['bank'])==g['opening']
 def get(k,v):
  assert np.all(v>=0);bal[:]+=v;D[k]+=v
 def spend(k,d):
  assert np.all(d>=0)
  v=np.minimum(bal,d);bal[:]-=v;low[:]=np.minimum(low,bal);D[k]+=v
  D['timing_gap']+=d-v
  return v
 def business(t,pay):
  key=t['buying_industry' if pay else 'supply_industry']
  if entity:
   key=key or t['buying_industry']
   assert key in ['F'+str(i) for i in range(7)],t
   x=vector();x[int(key[1])]=1;return x
  return owners[key] if key in owners else allowners
 def line(t,n,mode,key):
  return dict(t,amount_yen=int(n),settlement=mode,arrears_instrument=key,tx_id='I'+str(m)+'_'+str(len(more)))
 def adjust(t,n):
  if t['recipient']=='NFC':
   for k,v in wallet.parts(t,abs(n))[1].items():
    wallet.balance[k]+=v if n>0 else -v
    wallet.low[k]=min(wallet.low[k],wallet.balance[k]);assert wallet.balance[k]>=0
 more=[];pending=[];new={}
 ext=vector();gross=vector()
 for r in e:
  j=int(r['household'][1:]);ext[j]+=r['paid_yen'];gross[j]+=r['contract_yen']
 D['contract']=gross
 import labor_policy as lp
 events,_=lp.wage_events(tx,ex['labor_state'],lp.setup()['pop'])
 def recovered(t):
  if t['item']!='wage' or t['settlement']!='arrears_payment':return False
  v=vector()
  for part in events.pop(t['tx_id']):
   for hh,n in part.items():v[int(hh[1:])]+=n
  assert total(v)==t['amount_yen']
  get('salary_recovered',v)
  return True
 import aid5
 aid5.book(A,D,tx)
 get("benefits",D["aid5"])
 # Early transfers and spending. Receipts from sales are not used to authorize purchases.
 purchases=[t for t in tx if not t.get('reorder') and t['payer']=='HH' and 'private_consumption' in t['item'] and t['settlement']=='cash']
 for t in tx:
  if t.get('reference_tx_id')=='R01017':continue
  if t['recipient']=='HH' and t['payer']!='HH' and t['phase']==0 and t['settlement'] in ('cash','arrears_payment'):
   if recovered(t):continue
   if t['category']=='financial':A['ringfenced'][0]+=t['amount_yen']
   else:get('benefits',share(t['amount_yen'],size))
 value=sum(int(t['amount_yen']) for t in purchases)
 inside=[t for t in tx if t['payer']==t['recipient']=='HH' and t['item']=='private_consumption' and t['settlement']=='memo']
 memo=sum(t['amount_yen'] for t in inside)
 value+=memo
 if policy.get('h23'):
  import renew23
  renew23.down26(bal,spend,firm,D)
 rent=A['rent7']
 invoice=total(rent)
 if invoice:
  rr=[t for t in tx if t.get('reference_tx_id')=='R00630' and t['settlement']=='memo']
  assert rr and sum(t['amount_yen'] for t in rr)>=invoice
  left=invoice
  for row in rr:
   take=min(left,row['amount_yen'])
   assert row['reference_units']==row['amount_yen']
   row['amount_yen']-=take;row['reference_units']-=take;left-=take
   if not left:break
  rt=dict(rr[0],tx_id='LEASE7',recipient='BANK',item='leaseback',settlement='cash',phase=66,reference_tx_id='LEASE7',amount_yen=invoice,reference_units=invoice,asset_liability_effect='payment rail')
  tx.append(rt)
  first=spend('rent_paid7',rent)
  pending.append([rt,'rent_paid7',rent-first,total(first)])
 protected=D['deposit26']+A.get('debt24',vector())
 # Include internal purchases and nominal repricing in the same reservation.
 ceiling=np.where(protected>0,np.maximum(A['life'],opening-protected),bal)
 available=np.minimum(bal,ceiling)
 cap=np.minimum(available,want)
 # Price variation after quantity planning: actual invoiced budget limited by funds.
 if total(cap)<value:
  cap=np.minimum(available,np.ceil(want*value/max(1,total(plan))).astype('int64'))
  if total(cap)<value:
   # Only households with unencumbered funds can absorb the invoice price difference.
   slack=np.maximum(0,np.minimum(available,want)-cap)
   if total(slack)>=value-total(cap):cap+=share(value-total(cap),slack)
 D['encumbered24']=protected.copy()
 assert value<=total(cap),(value,total(cap))
 amount=vector();amount[rank]=share(value,cap[rank])
 assert np.all(amount<=bal)
 D['internal_part']=share(memo,amount)
 spend('essential',np.minimum(amount,A['life']-rent));spend('optional',np.maximum(0,amount+rent-A['life']))
 D['essential']+=rent
 D['wish']=consumption_wish;D['raw_income']=raw_income;D['unbought']=np.maximum(0,D['wish']-amount-rent)
 invest=sum(t['amount_yen'] for t in tx if t['payer']=='HH' and t['item']=='housing_investment' and t['settlement']=='cash')
 own=np.maximum(0,opening-plan-A['life'])*A['owner']*(~minor)
 if policy.get('h23'):
  import renew23
  renew23.purchase(bal,spend,get,firm,D)
  assert invest==0
 else:
  assert invest<=total(own)
  inv=share(invest,own);assert np.array_equal(spend('housing',inv),inv)
 if policy.get('housing') and not policy.get('h23'):
  memo_home=sum(t['amount_yen'] for t in tx if t['payer']=='HH' and t['item']=='housing_investment' and t['settlement']=='memo')
  self_amount=(memo_home*policy['self_pct']+50)//100
  D['self_build']=share(self_amount,weights[2])
  order=share(memo_home-self_amount,A['house']*(weights[2]==0))
  D['ordered']=order
  old=A.get('home_due',vector())
  paid=spend('builder_paid',old+order)
  A['home_due']=old+order-paid
  D['builder_receivable'][2]=total(A['home_due'])
  firm[2]+=total(paid);D['builder_in'][2]=total(paid)
  assert total(old)+total(order)==total(paid)+total(A['home_due'])
 # Market transactions of household enterprises, by observed payer and industry.
 for t in tx:
  if t['recipient']=='HH' and t['payer']!='HH' and 0<t['phase']<61 and recovered(t):continue
  if t['recipient']=='HH' and t['payer']!='HH' and 0<t['phase']<61 and t['settlement']=='cash':
   (fin if entity else get)('sales',share(t['amount_yen'],business(t,False)))
 # Internal sales and purchases, explicit household transfers, no duplicate national postings.
 for t in tx:
  if t['payer']==t['recipient']=='HH' and t['item']=='private_consumption' and t['settlement']=='memo':
   (fin if entity else get)('internal_sale',share(t['amount_yen'],business(t,False)))
 def charge(t,k,d):
  v=(fout if k=='inputs' and entity else spend)(k,d);pending.append([t,k,d-v,total(v)])
 for t in tx:
  if t['payer']=='HH' and t['recipient']!='HH' and t['settlement']=='cash' and (t['phase']<61 or t['item'] in ('domestic_vat','other_production_tax')) and t['item'] not in ('housing_investment','major_repair','prepayment26') and 'private_consumption' not in t['item']:
   if t.get('owner_cost'):
    basis=A['house']*A['owner']
    amount=share(t['amount_yen'],basis)
    D[t['owner_cost']+'_bill']+=amount
    charge(t,'living_external',amount)
    D[t['owner_cost']+'_paid']+=amount-pending[-1][2]
   elif entity and not t['buying_industry']:charge(t,'living_external',share(t['amount_yen'],size))
   else:charge(t,'inputs',share(t['amount_yen'],business(t,True)))
 assert total(ext)==sum(t['amount_yen'] for t in tx if t['recipient']=='HH' and t['payer']!='HH' and t['item']=='wage' and t['settlement']=='cash')
 get('wage',ext)
 if entity:
  D['before_pay']=firm.copy()
  for j in range(7):
   k='F'+str(j);r=vector()
   for row in e:
    if row['industry']==k and row['employer']=='HH':r[int(row['household'][1:])]+=row['contract_yen']
   claim=A.get('w_claim'+k,vector())
   D['old_due'][j]=total(claim);D['payroll'][j]=total(r)
   bill=claim+r
   d=vector();d[j]=total(bill)
   v=fout('pay',d);got=share(total(v),bill)
   A['w_claim'+k]=bill-got;get('internal_wage',got)
 else:
  for k,d,r in wages(e):
   due=d+A.get('w_due'+k,vector());claim=r+A.get('w_claim'+k,vector())
   paid=spend('operator_pay',due);got=share(total(paid),claim)
   get('internal_wage',got)
   A['w_due'+k]=due-paid;A['w_claim'+k]=claim-got
   assert total(due-paid)==total(claim-got)
   D['unpaid_wage']+=due-paid;D['wage_claim']+=claim-got
 # Old non-principal claims. Bank interest recovery is already proposed by lifecycle.
 for key,d in prior.items():
  t=templates[key];v=(fout if entity and t.get('biz') else spend)('prior_paid',d)
  if not t.get('biz') and t['item'] in ('household_income_tax','household_actual_social_contributions_to_G','loans_legacy_interest','nonprofit_current_transfers'):
   D['n4_old']+=v
  if t['item']=='leaseback':D['rent_old7']+=v
  if t.get('owner_cost'):D[t['owner_cost']+'_old_paid']+=v
  if total(v):
   r=line(t,total(v),'arrears_payment',key);r.update(category='financial',item='household_recovery',io_cell='',gdp_component='',phase=66)
   r.pop('life_interest',None);r.pop('financial_product',None)
   more.append(r);adjust(t,total(v))
  new[key]=d-v
  if key=='life_due_BANK_HH':g['recovered']=total(v)
 for t in tx:
  if t['item']=='leaseback' or t.get('reorder') or t['payer']==t['recipient'] or t['phase']<61:continue
  item=t['item'];v=t['amount_yen']
  if t['recipient']=='HH' and recovered(t):continue
  if t['recipient']=='HH' and t['settlement']=='cash' and item!='wage':
   typ='benefits' if 'benefit' in item else 'sales' if item=='production_subsidy' else 'other'
   w=business(t,False) if typ=='sales' else A['term'] if 'time_deposit' in item else A['demand'] if 'transaction_deposit' in item else size
   (fin if entity and typ=='sales' else get)(typ,share(v,w))
  if t['payer']!='HH':continue
  if item=='legacy_interest_recovery':
   t['amount_yen']=0;continue
  if t['settlement']!='cash' or item in ('domestic_vat','other_production_tax'):continue
  if item=='household_income_tax':charge(t,'tax',share(v,gross))
  elif item=='household_actual_social_contributions_to_G':charge(t,'social',share(v,gross))
  elif item=='loans_legacy_interest':
   k=t['recipient'].lower();charge(t,k+'_interest',share(v,A[k]))
  elif item=='nonprofit_current_transfers' and policy.get('stage_x')==2 and t['reference_tx_id']=='R01040':
   assert gift is None and t['recipient']=='NPISH'
   gift=t
  elif item=='nonprofit_current_transfers':charge(t,'transfer',share(v,size))
  elif item.startswith('employer_'):charge(t,'inputs',share(v,business(t,True)))
  else:raise ValueError(t)
 if entity:
  for j in range(7):
   k='w_claimF'+str(j);bill=A[k];d=vector();d[j]=total(bill)
   if retry_pay:
    v=fout('second',d);got=share(total(v),bill)
    D['second_receipt']+=got;get('internal_wage',got);bill-=got
   D['wage_claim']+=bill;D['biz_due'][j]=total(bill)
  assert np.array_equal(D['old_due']+D['payroll'],D['biz_pay']+D['biz_second']+D['biz_due'])
  assert total(D['internal_wage'])==total(D['biz_pay']+D['biz_second'])
 for t,k,d,paid in pending:
  biz=entity and k=='inputs'
  if biz:t['biz']=True
  r=(fout if biz else spend)('retry',d) if stage>=3 else vector();
  if t.get('owner_cost'):D[t['owner_cost']+'_paid']+=r
  if not biz:D[k]+=r;D['timing_gap']-=d-r
  gap=total(d-r);paid+=total(r)
  assert paid+gap==t['amount_yen']
  if k=='bank_interest':g.update(paid_interest=paid,new_unpaid=gap)
  if gap:
   key='life_due_BANK_HH' if k=='bank_interest' else 'hhdue_'+t['reference_tx_id']+'_'+t['recipient']
   templates[key]=t.copy();new[key]=new.get(key,vector())+d-r
   if not sync6.enabled:adjust(t,-gap)
   more.append(line(t,gap,'accrual',key));t['amount_yen']=paid
 if invoice:
  for x in [rt]+more:
   if x['item']=='leaseback':x['reference_units']=x['amount_yen']
  D['rent_new7']=rent-D['rent_paid7']
  assert total(D['rent_paid7'])==rt['amount_yen']
 prior={k:d for k,d in new.items() if total(d)}
 g['unpaid']=total(prior.get('life_due_BANK_HH',[]))
 from lifecycle import update
 due=A['overdue']+share(g['scheduled']-total(A['overdue']),A['bank']-A['overdue'])
 assert np.all(due<=A['bank'])
 p=spend('principal',due);A['overdue']=due-p;A['bank']-=p
 principal=next((t for t in tx if t['payer']=='HH' and t['item']=='legacy_principal'),None)
 if principal is None:
  assert g['scheduled']==total(due)==total(p)==0
 else:
  assert total(p)<=principal['amount_yen']
  principal['amount_yen']=total(p)
 g['cumulative']=g['initial']-g['opening'];g['missed_months']=int(A['late'].max())
 update(g,total(p),m)
 assert total(A['bank'])==g['principal_yen']
 if policy.get('h23'):renew23.payments(tx,m,bal,spend,preview,ex['credit_state'])
 tx[:]=[t for t in tx if t['amount_yen']]+more
 if policy.get('h23') and not preview:
  renew23.close24(ex,tx,bal,spend,get,firm,D,m,late)
 if entity:
  D['biz_arrears']=sum((v for k,v in prior.items() if templates[k].get('biz')),vector())
  assert np.array_equal(firm,D['firm_open']+D['builder_prepaid26']-D['builder_return26']+D['biz_sales']+D['builder_in']+D['biz_internal_sale']-D['biz_inputs']-D['biz_retry']-D['biz_pay']-D['biz_second']-D['biz_prior_paid'])
 D['pre_gap']=np.maximum(A['life']-D['essential'],0)
 D['reorder']=late.copy()
 assert total(late)==sum(t['amount_yen'] for t in tx if t.get('reorder'))
 assert np.all(late<=bal),(m,max(late-bal))
 spend('essential',np.minimum(late,D['pre_gap']));spend('optional',np.maximum(0,late-D['pre_gap']))
 D['unbought']=np.maximum(0,D['unbought']-late)
 D['term_release']=redeem.copy()
 if total(redeem):
  tx.insert(0,dict(tx[0],tx_id='IR_term',item='time_deposit_redemption',category='financial',settlement='conversion',payer='HH',recipient='BANK',instrument='',io_cell='',gdp_component='',amount_yen=total(redeem),phase=0))
 if gift is not None and not preview:
  wish=share(gift['amount_yen'],size)
  gap=np.maximum(0,A['life']-D['essential']-D['internal_buy'])
  dues=sum(prior.values(),vector())-D['biz_arrears']+A['overdue']+A['home_due']
  D['gift_balance']=bal.copy();D['gift_dues']=dues;D['gift_wish']=wish
  D['gift_room']=gift_room(bal,gap,dues+A.get('debt24',0))
  paid=spend('transfer',np.minimum(wish,D['gift_room']))
  D['gift_skipped']=wish-paid
  gift['amount_yen']=total(paid)
  if not total(paid):tx.remove(gift)
 # Deposit just enough physical currency to fund each household's own payments.
 note=np.maximum(0,A['cash']-low) if stage>=4 else vector();A['cash']-=note;A['demand']=bal-(A['cash'] if stage>=4 else 0)
 if total(note):
  tx.insert(0,dict(tx[0],tx_id='I_cash',item='currency_deposit',category='financial',settlement='hand_to_bank',payer='HH',recipient='BANK',instrument='',io_cell='',gdp_component='',amount_yen=total(note),phase=0))
 D['currency_deposit']=note;D['low']=low;D['new_unpaid']=sum([d for _,k,d,_ in pending if not(entity and k=='inputs')],vector())-D['retry']
 D['arrears']=sum(prior.values(),vector())-D['biz_arrears'];D['overdue']=A['overdue'];D['due']=due
 D['liquid']=bal;D['opening']=opening;D['draw']=np.maximum(opening-bal,0);D['saving']=np.maximum(bal-opening,0)
 missed=A['overdue']>0
 for key,val in prior.items():
  if key=='life_due_BANK_HH' or templates[key]['item']=='loans_legacy_interest':missed|=val>0
 A['late']=np.where(missed,A['late']+1,0);A['streak']=np.where(D['draw']>0,A['streak']+1,0)
 D['net']=bal-opening-D['rent_new7']+D['essential']+D['optional']+D['internal_buy']+D['housing']+D['builder_paid']+p-D['redemption']
 if policy.get('h23'):
  D['net']+=D['deposit26']-D['refund26']+D['credit_principal']-D['loan23']+D['external23']-D['housing']
 D['gap']=np.maximum(0,A['life']-D['essential']-D['internal_buy'])
 A['short']=np.where(D['gap']>0,A['short']+1,0)
 D['head']=eligible(D['net']+D['bank_interest']+D['ofi_interest'],A['life'],due+D['bank_interest']+D['ofi_interest'],A['late'],minor) if stage>=5 else vector()
 D['gross_short']=np.maximum(0,A['life']-opening-D['benefits'])
 if stage>=6:
  import home_g
  price=home_g.active['price']
  D['home_cash']=np.maximum(0,bal-A['life'])
  D['home_limit']=np.minimum((D['head']/(1/conf['months']+conf['annual']/12)).astype('int64'),int(price*conf['ltv']))
  D['home_test']=((D['home_cash']+D['home_limit']>=price)&(~minor)&(~A['owner'])&(A['late']==0)).astype('int64')
 assert total(D['internal_sale']+D['biz_internal_sale'])==total(D['internal_part'])==memo
 assert total(D['essential']+D['optional'])==value+total(late)+invoice
 assert np.all(low>=0) and np.all(A['demand']>=0)

settings=json.loads(Path("ir_config.json").read_bytes())
def configure(name):
 global entity,normal,reorder,retry_pay,release,late,redeem
 import labor_policy as lp,model_r,activity,simulate,inspect
 entity=name!='R2';normal=name!='R1';reorder=name in ('R4','R6','T');retry_pay=name in ('R5','R6','T');release=name in ('R6','T')
 late=vector();redeem=vector()
 A['firm']=vector()
 pop=lp.setup()['pop']
 before={p:r['household'] for p,r in pop.items()}
 # no micro ages or gender on file. Form synthetic ages inside each preserved band.
 ages={p:(int(p)%15 if r['age_group']=='0–14' else 65+int(p)%25 if r['age_group']=='65+' else (15+int(p)%50 if r['initial_role']=='nonlabor' else 18+int(p)%47)) for p,r in pop.items()}
 if normal:
  def members(h):return [p for p,r in pop.items() if r['household']==h]
  def adult(h):return [p for p in members(h) if ages[p]>=18]
  for h in lp.setup()['sizes']:
   if adult(h):continue
   kid=members(h)[0]
   donor=next(p for p,r in pop.items() if r['initial_role']=='nonlabor' and 30<=ages[p]<=55 and len(adult(r['household']))>1 and any(ages[j]>=ages[kid]+18 for j in adult(r['household']) if j!=p))
   pop[donor]['household'],pop[kid]['household']=h,pop[donor]['household']
  for j,r in enumerate(M):
   h=r['id'];mm=members(h);assert len(mm)==r['n'] and adult(h)
   r['child']=sum(ages[p]<18 for p in mm)
  minor[:]=False
  costs=model_r.costs(A)
  if experiment=='N2':
   rates={'0–14':29490,'15–64':36743,'65+':31160}
   individual=np.array([sum(rates[pop[p]['age_group']] for p in members(h)) for h in A['id']])
   shared=np.array([40670,45010,49900,51660,52070])[A['n']-1]
   A['life']=individual+shared+costs[1]+costs[2]
   A['rent7']=vector();A['base7']=individual+shared
   A['rate7']=vector()
   for mask in [A['n']==1,A['n']>1]:
    tenants=mask&~A['owner']
    A['rate7'][mask]=round(Fraction(total(costs[1][tenants]),int(sum(tenants))))
   assert total(individual)==34368046 and total(shared)==20559180 and total(A['life'])==63332278
  else:
   A['life']=alloc(total(A['life']),costs.sum(axis=0))
   assert total(A['life'])==70401473
  rows=[]
  for p,r in pop.items():
   h=r['household'];guard=max(adult(h),key=lambda i:ages[i]) if ages[p]<18 else ''
   rows.append(dict(person=p,age_proxy=ages[p],age_group=r['age_group'],role=r['initial_role'],old=before[p],new=h,guardian=guard))
  assert all(before[p]==r['household'] for p,r in pop.items() if r['initial_role']!='nonlabor')
  dump(str(folder/'population'),rows)
 if policy:
  global weights,reserve
  import engine
  own=firms([dict(employment_state=r['initial_role'],industry=r.get('industry'),household=r['household']) for r in pop.values()])
  weights=[own['F'+str(i)] for i in range(7)]
  reserve=vector()
  for t in __import__('family12').plan():
   if t.get('owner_cost'):continue
   if t['payer']=='HH' and t['buying_industry'] and (t['item']=='wage' or (t['recipient']!='HH' and t['settlement']=='cash' and t['item'] in ('domestic_input','import_intermediate','import_tax_intermediate','other_production_tax','domestic_vat','employer_actual_gov','employer_actual_pension'))):
    reserve[int(t['buying_industry'][1])]+=int(t['amount_yen'])*policy['months']
  initial=A['demand'].copy();rows=[]
  for j,w in enumerate(weights):
   funds=A['demand']*(w>0)
   part=share(min(total(funds),int(reserve[j])),funds)
   A['demand']-=part;A['firm'][j]=total(part)
   for i in np.flatnonzero(w):
    rows.append(dict(f=j,id=A['id'][i],weight=w[i],initial=initial[i],transfer=part[i],target=reserve[j]))
  for row in rows:row['remaining']=A['demand'][list(A['id']).index(row['id'])]
  assert min(A['demand'])>=0 and total(initial)==total(A['demand'])+total(A['firm'])
  dump(str(folder/'owners'),rows)
 if reorder:
  src=inspect.getsource(activity.build_actual)
  loc='    for (i,j),opening_amount in raw_initial.items():'
  assert src.count(loc)==1
  activity.order_end=order_end
  exec(src.replace(loc,'    order_end(locals())\n'+loc),activity.__dict__)
  simulate.build_actual=activity.build_actual

def order_end(ctx):
 import labor_policy as lp,activity as ac
 global late,A,D,prior,templates
 late=vector()
 jobs=ctx['labor_state']['jobs']
 pp={p:dict(person=p,household=r['household'],industry=jobs.get(p,[r.get('industry',''),''])[0],employer=jobs.get(p,['',''])[1],employment_state=r['initial_role'],contract_yen=0,paid_yen=0) for p,r in lp.setup()['pop'].items()}
 for t in ctx['tx']:
  if t['item']!='wage' or not t['buying_industry'] or t['settlement']=='arrears_payment':continue
  w=lp.pay_weights(jobs,t['buying_industry'],t['payer'])
  for p,n in lp.spread(t['amount_yen'],w).items():
   pp[p]['contract_yen']+=n
   if t['settlement']=='cash':pp[p]['paid_yen']+=n
 # Reservation from already posted flows; preview never changes live balances
 snap=A,prior,templates
 A,prior,templates=copy.deepcopy(snap)
 tx=copy.deepcopy(ctx['tx'])
 tx.append(dict(payer='HH',recipient='BANK',phase=66,item='legacy_principal',amount_yen=10**12,settlement='legacy_principal'))
 clear(tx,copy.deepcopy(dict(book=ctx['book'],credit_state=ctx['credit'],wallet=ctx['wallet'],labor_state=ctx['labor_state'])),list(pp.values()),ctx['month'],preview=True)
 A,prior,templates=snap
 room=np.where((D['arrears']+D['overdue']==0)&(D['benefits']+D['wage']+D['internal_wage']>0),D['liquid'],0)
 room=np.minimum(room,np.maximum(D['gap'],D['liquid']-A.get('debt24',0)))
 for wish in [D['gap']]+([np.maximum(0,D['unbought']-D['gap'])] if settings['optional'] else []):
  left=np.minimum(wish,room)
  for f in ac.GOODS:
   if not total(left):break
   ref=next((t for t in ctx['source'] if t['item']=='private_consumption' and t['payer']=='HH' and t['recipient']=='NFC' and t['supply_industry']==f and t['settlement']=='cash'),None)
   if not ref:continue
   price=ctx['price'](ref)
   units=ac.affordable_units(ctx['finished'][f],price,total(left))
   n=ac.invoice(units,price)
   if not n:continue
   assert ctx['emit'](ref,n,64,True,units,price)==units
   assert ctx['tx'][-1]['amount_yen']==n
   ctx['tx'][-1]['reorder']=True
   ctx['finished'][f]-=units
   for k in ['final_sold','final_demand']:ctx['industry'][f][k]+=units
   for k in ['final','private_consumption']:ctx['stats'][k]+=units
   pay=share(n,left);late+=pay;left-=pay;room-=pay
   assert min(room)>=0


def decision_income():

 # Attribute at most current net trading receipts. Exclude builder advances and old claims.
 net=D['biz_sales']+D['biz_internal_sale']-D['biz_inputs']-D['biz_retry']-D['biz_pay']-D['biz_second']-D['biz_prior_paid']
 for j,w in enumerate(weights):
  paid=int(D['distributed'][j])
  current=min(paid,max(0,int(net[j])))
  part=share(paid,w)
  D['n4_business']+=share(current,part)
 assert np.all(D['received']>=D['n4_business'])
 D['n4_unassigned']=D['received']-D['n4_business']
 common=D['benefits']+D['other']+D['internal_wage']+D['salary_recovered']+D['n4_business']
 common=common-D['bank_interest']-D['ofi_interest']-D['credit_interest_cash']-D['credit_interest_recovery']-D['transfer']-D['n4_old']
 A['n4_actual']=common+D['wage']-D['tax']-D['social']
 if 'n4_ref' not in A:A['n4_ref']=A['n4_actual'].copy()
