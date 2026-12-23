from extra26 import *
os.chdir('run')
cases=[]
for net,adv,due,expect in [(100,0,0,100),(100,60,0,40),(100,0,40,60),(100,60,40,0),(100,30,40,30),(100,30,20,50),(22330428,24233530,0,0),(100,5,10,85),(-2,0,0,0)]:
 v=dict(advance26=[adv//2,adv-adv//2,500],route24=[1,1,0])
 c=dict(refunds26=[dict(route='builder',balance=due),dict(route='external',balance=900)])
 assert a.distributable261(net,2,v,c)==expect and a.distributable261(net,3,v,c)==max(net,0)
 cases.append(dict(net=net,advance=adv,due=due,distributed=expect,passed=1))
def funding(free,cap,pool,expected,route='external'):
 c=dict(refunds26=[dict(route=route,idx=1,project='art',balance=6000000,month=15)])
 hg.active=dict(jobs=[],other24=100,plan24=100,base24=100,cap24=100,io24=80,wages24=0,capital23=100,liq23=200,open24=0)
 need=r.forecast(100,c)
 assert need==100+(6000000 if route=='external' else 0)
 gap=max(0,need-free-100)
 cost=Q(1,42)+Q(1,600)
 _,ok,_=cp.limits20(cap,0,0,gap,cost,cost,True,False)
 key=('F2','working');q=hg.split(pool,{key:ok,('HH','housing'):0})
 r.admit(q,[dict(industry='F2',purpose='working',own_after_debt_yen=free+100)],{})
 n=q[key];assert n==expected
 if route=='external':
  ledger=engine.Ledger(copy.deepcopy(state))
  t=[{}];j=dict(idx=1,project='art',price=6000000,route=route,advance=6000000,start=0,ready=1,own=6000000)
  a.A=copy.deepcopy(A);hg.active={'jobs':[j]}
  r.prepay(t,dict(HH=6000000,NFC=0),Wallet(0),14)
  c={};r.cancel26(a.A,j,c,t,15,0,'contractor')
  assert clear(t[1:],ledger)==(0,0)
  def settle(saved):
   l=engine.Ledger(saved[0]);z=saved[1];tx=[{}]
   if n:tx.append(cp.credit_tx({},0,'F2',n,'credit_draw','F2test'))
   x={};r.repayments26(z,tx,16,Wallet(n+free),a.A['firm'],lambda *args:None,x)
   if tx[1:]:assert clear(tx[1:],l)==(0,0)
   assert sum(u['balance'] for u in z['refunds26'])==l.b['HH','financial_asset:construction_refund / NFC']==gap-n
   assert x['returns26'][0]['paid']==free+n
   return snap(l),z
  saved=[snap(ledger),c]
  assert settle(copy.deepcopy(saved))==settle(json.loads(json.dumps(saved)))
  if n:
   z=dict(issued_month=16,issued_yen=n,term_months=42,monthly_rate='1/600',principal_yen=n,delinquent_principal_yen=0,unpaid_interest_yen=0)
   assert cp.dues(z,16)==(0,0) and sum(cp.dues(z,17))>0
 return dict(route=route,own=free,room=cap,pool=pool,applied=gap,approved=n,executed=n,residual=0,passed=1)
sync6.bids25={}
for args in [(6000000,0,0,0),(0,0,6000000,0),(0,999999,0,0),(0,999999,6000000,6000000),(1000000,999999,2000000,2000000),(0,999999,6000000,0,'builder')]:
 cases.append(funding(*args))
def trial261(st,m):
 z=funding(1000000,999999,2000000,2000000)
 st['state']['draw']+=z['executed'];sync6.actual25[5]=10;sync6.finish([])
 return st['state']
with tempfile.TemporaryDirectory() as tmp:
 assert sync6.resolve(trial261,dict(state=dict(draw=0)),16,a,P(tmp))['draw']==2000000
 assert json.loads((P(tmp)/'sync.jsonl').read_text())['passes']==2
cases.append(dict(test='sync loan and repayment',passed=1))
os.chdir('..');write('newtests',cases);print(len(cases))
