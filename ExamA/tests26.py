from audit26 import *
import tempfile,copy
from types import SimpleNamespace as NS
from collections import defaultdict
from fractions import Fraction as Q
tests=[];grid=[]
def test(name,v):
 assert v,name
 tests.append(dict(test=name,passed=1))
g=rows('shortmonthly.csv');p=rows('shortprojects.csv')
test('short',len(rows('shortchecks.csv'))==len(g)==12)
test('restart',[z['equal'] for z in rows('shortresume.csv')]==['True']*2)
test('opening ages',get(path(4,'_short'),1)['a']['age23']==json.loads(P('ages.json').read_bytes()))
test('contracts',max(Counter(t['project'] for t in p if int(t['booked'])).values())==1)
test('retries',any(json.loads(l)['passes']>1 for l in (path(4,'_short')/'sync.jsonl').read_text().splitlines()))
test('paid first',all(not int(t['advance']) or int(t['booked']) for t in p))
test('commitments',all(int(t['open24'])+int(t['approved'])-int(t['release24'])-int(t['draw'])==int(t['end24']) for t in g))
test('limits',all(int(t['corporate'])+int(t['approved'])<=int(t['free24']) for t in g))
test('no draw during work',all(not int(t['draw']) or int(t['closed']) for t in p))
test('full prepayment',any(int(t['closed']) and not int(t['draw']) for t in p))
test('credit history',all(int(t['credit_receipts'])==int(t['offset'])+int(t['collected'])-int(t['prepayment'])-int(t['loss'])+int(t['waiver']) for t in g))
state=get(path(4,'_short'),1)['engine']['state']
os.chdir('run');sys.path[:0]=['.','engine']
import renew23 as r,engine,credit_policy as cp,numpy as np,sync6,simulate,integrated_accounts as ia
a=r.hh;hg=r.hg;a.init(42,6);r.init(json.loads(P('house23.json').read_bytes()));a.reserve=a.vector();a.A['firm']=a.vector()
A=copy.deepcopy(a.A)
class Wallet:
 def __init__(self,n):self.balance={'F2':n};self.low={'F2':n}
 def usable(self,f):return self.balance[f]
def clear(tx,ledger):
 b=ledger.b.copy()
 engine.roll(ledger,tx)
 z=ledger.close()
 rr,stats=ia.accounts(tx,[],ledger,z,{},(0,0,0),{'inventory':0},Q(1))
 assert all(not i['net_worth_residual_yen'] and not i['finance_residual_yen'] for i in rr)
 return b['HH','equity:net_worth']-ledger.b['HH','equity:net_worth'],b['NFC','equity:net_worth']-ledger.b['NFC','equity:net_worth']
def snap(l):
 return dict(balance_sheet=[dict(t,amount_yen=t['closing_yen']) for t in l.close()],financial=l.claims)
def artificial(kind,w,room,cause='contractor'):
 a.A=copy.deepcopy(A);v=a.A;L=engine.Ledger(copy.deepcopy(state))
 start=6000000
 j=dict(project='1-3',idx=1,route='external',kind=kind,price=30000000,size=30000000,need=24000000,own=start,advance=start,left=30000000,start=0,ready=1,offer=w,units=0,paid=0,capital=0,repair=0,offset=0)
 hg.active=dict(jobs=[j]);tx=[{}]
 r.prepay(tx,dict(HH=start,NFC=0),Wallet(0),3)
 assert clear(tx[1:],L)==(0,0)
 assert v['advance26'][1]==start
 v['reserve24'][1]=24000000
 if w:
  rr,n=r.deliver(w,w,True,[],{},None,1)
  t=dict(tx[-1],tx_id='work',amount_yen=w,reference_units=w,settlement='accrual',arrears_instrument='construction_due',instrument='',category='capital',item='housing_investment',io_cell='Y/F2/housing',repair23=rr)
  work=[t]
  r.classify(work,Counter(),defaultdict(Counter))
  clear(work,L)
 assert j['capital']==(w if kind==2 else w//2) and j['repair']==w-j['capital']
 assert j['offset']==min(start,w) and v['advance26'][1]==max(0,start-w)
 L=engine.Ledger(snap(L));c={};wallet=Wallet(room);d=defaultdict(a.vector)
 def receive(k,x):d[k]+=x
 tx=[{}];r.cancel26(v,j,c,tx,15,w,cause)
 r.repayments26(c,tx,15,wallet,v['firm'],receive,hg.active)
 loss=w if cause=='contractor' else 0
 obligation=start if cause=='contractor' else max(0,start-w)
 paid=min(room,obligation);left=obligation-paid
 assert j['loss']==loss and j['released']==24000000 and d['refund26'][1]==paid
 assert v['debt24'][1]==(0 if cause=='contractor' else max(0,w-start))
 assert clear(tx[1:],L)==(loss,-loss)
 assert L.b['HH','financial_asset:construction_refund / NFC']==left
 assert L.b['HH','financial_asset:construction_advance / NFC']==0
 assert L.b['HH','liability:construction_due / NFC']==-6995938-v['debt24'][1]
 def recover(z):
  l=engine.Ledger(z[0]);t=[{}];dest=[]
  r.repayments26(z[1],t,16,Wallet(start),v['firm'],lambda k,v:dest.append(int(sum(v))),{})
  assert clear(t[1:],l)==(0,0) and not z[1]['refunds26'] and sum(dest)==left
  return snap(l)
 z=[snap(L),c];assert recover(copy.deepcopy(z))==recover(json.loads(gzip.decompress(gzip.compress(json.dumps(z).encode()))))
 return dict(kind=kind,work=w,capital=j['capital'],repair=j['repair'],offset=j['offset'],waiver=j['waiver'],obligation=obligation,paid=paid,carry=left,recovered=left,loss=loss,hh_change=loss,nfc_change=-loss,residual=0,cause=cause)
for k in [1,2]:
 for w in (0,4000000,5999999,6000000,6000001,10000000):
  for cash in [0,2000000,6000000]:
   grid.append(artificial(k,w,cash));test(f'contractor {k} {w} {cash}',True)
  grid.append(artificial(k,w,2000000,'household'));test(f'household {k} {w}',True)
os.chdir('..');write('boundary',grid);print(len(grid))

os.chdir('run')
def bid(cash,credit,quota,slots=100,count=1,route='external'):
 a.A=copy.deepcopy(A);a.A['firm'][2]=cash
 js=[dict(idx=i,route=route,left=100,eligible=80 if route=='external' else 0,start=0,need=80 if route=='external' else 0,raw_eligible=0,candidate=1,blocked=False,ready=0,price=100,advance=0,own=100,project=str(i)) for i in range(1,count+1)]
 hg.active=dict(jobs=js,other24=0,plan24=slots,base24=100,cap24=slots,io24=80,wages24=0,capital23=100,liq23=200,open24=0)
 need=r.forecast(80*count)
 q={('F2','working'):credit,('HH','housing'):quota}
 r.admit(q,[dict(industry='F2',purpose='working',own_after_debt_yen=cash)],{})
 return js,q,need
for params,expect in [((60,0,80),1),((59,0,80),0),((59,1,80),1),((60,0,79),0),((80,0,0,0),0),((60,0,160,200,2),1)]:
 js,q,need=bid(*params)
 test(str(params),sum(t['ready'] for t in js)==expect and q['HH','housing']==80*expect and sum(t['advance'] for t in js)==20*expect)
test('working need',bid(0,60,80)[2]==60)
test('no unmatched working draw',bid(0,60,79)[1]['F2','working']==0)
for mode,amt in [('self',0),('builder',100)]:
 js,q,_=bid(80,0,0,route=mode)
 d=defaultdict(a.vector);bal=a.vector();bal[1]=100
 r.down26(bal,lambda k,v:v,a.A['firm'],d)
 test(mode,js[0]['ready'] and d['deposit26'][1]==amt and a.A['firm'][2]==80+amt)
bid(60,0,80);bal=a.vector();bal[1]=19
sync6.hints={};
try:r.down26(bal,lambda k,v:v,a.A['firm'],defaultdict(a.vector))
except sync6.Retry:test('one yen short',1 in sync6.reject26)
else:raise AssertionError
sync6.reject26.clear()
def idle(n,reason,left=60,limit=80):
 a.A=copy.deepcopy(A);i=1
 for k,v in dict(idle24=n,start24=1,price24=100,reserve24=80,spent23=40).items():a.A[k][i]=v
 j=dict(idx=i,id='H001',project='1-1',start=1,route='external',units=60-left,left=60,paid=60-left,old_claim=40,price=100,reason=reason,stop=0,approved=0,released=0)
 hg.active=dict(jobs=[j],rate='1/1200',schedule=[],old24=limit,open24=80,free24=0,nfc=0,limit=limit,draw=0)
 ex=dict(credit_state={'homes':[]},credit_bank={},wallet=Wallet(0))
 bal=a.vector();bal[i]=1000;d=defaultdict(a.vector);tx=[{}]
 r.close24(ex,tx,bal,lambda k,v:v,lambda k,v:None,a.A['firm'],d,20,a.vector())
 return j,ex['credit_state']['homes']
test('11 months',not idle(10,'builder_funds')[0]['stop'])
test('12 can continue',not idle(11,'supply')[0]['stop'])
for cause in ('builder_funds','builder_capacity'):
 j,_=idle(11,cause);test(cause,j['stop'] and j['loss']==40 and j['refund']==20 and j['end_limit']==0)
test('bank wait',idle(11,'',0,79)[0]['end_limit']==80)
j,l=idle(11,'',0)
test('residual only',j['received']==80 and l[0]['issued_yen']==80)
l[0].update(issued_yen=240000,principal_yen=240000)
test('service',cp.dues(l[0],20)==(0,0) and cp.dues(l[0],21)==(1000,200))
for m in range(21,261):cp.service(dict(loans=l),lambda f:999999,m,lambda *a:None)
test('240 months',not l[0]['principal_yen'])
test('same credit ceiling',hg.split(60,{'corp':60,'housing':60})['housing']==30)
test('prior obligations',cp.stock20(100,100,0,0,0,0,0,40,dict(h=1,cash=1,other=0))['S']==60)
for b,expected in [(0,0),(50,20)]:
 t=dict(idx=1,price=100,income=10000000,service=0,bar25=False,extra_quote=20)
 test('top up '+str(b),r.extra25(t,dict(band='normal',rate='1/1200'),30,b,True)==expected)
sync6.enabled=True
for k in [1,2]:
 def trial(st,m):
  ans=artificial(k,10000000,2000000)
  st['state']['loss']+=ans['loss'];st['state']['paid']+=ans['paid']
  sync6.actual25[5]=10
  sync6.finish([])
  return st['state']
 with tempfile.TemporaryDirectory() as tmp:
  ans=sync6.resolve(trial,dict(state=dict(loss=0,paid=0)),1,a,P(tmp))
  test('retry '+str(k),ans==dict(loss=10000000,paid=2000000) and json.loads((P(tmp)/'sync.jsonl').read_text())['passes']==2)
os.chdir('..');save('tests.csv',tests);print(len(tests))

