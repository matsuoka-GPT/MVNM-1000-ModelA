import sys,gzip,ast,json,csv
from pathlib import Path as P
def read(p):return json.load(gzip.open(p))
sys.path.insert(0,'ExamA/run/engine')
from engine import Ledger,spread,ref
w={x['industry']:int(x['cash_deposits_yen']) for x in ref('industry_initial_stocks')}
tree=ast.parse(P('ExamA/run/engine/activity.py').read_text())
exec(ast.unparse(next(x for x in tree.body if getattr(x,'name','')=='simultaneous')))
tx=read(next(P('ExamA/run/valid').glob('*C4_short/01.gz')))['engine']['tables']['transaction_results']
a,b=[x for x in tx if x.get('paired_yen')]
checks=[]
for lab,n,c in [('full',20000000,10000000),('NFC',20000000,0),('ROW',0,10000000),('partial',100,1),('zero',0,0),('different',1,0),('round',2,0)]:
 free={k:(i if lab=='different' else c) for i,k in enumerate(w)}
 gross,credit,debit=simultaneous(5242152,16730432,n,free,w)
 assert all(free[f]+credit[f]>=debit[f] for f in w)
 assert gross<=5242152+n and gross>=5242152
 assert all(any(spread(v,w)[k]+free[k]<debit[k] for k in w) for v in range(gross+1,min(5242152+n,16730432)+1))
 l=Ledger(read(next(P('ExamA/run/valid').glob('*C4_short/01.gz')))['engine']['state'])
 for p,v in [('ROW',n),('NFC',sum(free.values()))]:l.b[p,l.rails[p]]=v
 l.apply(dict(a,amount_yen=gross));l.apply(b)
 assert l.cash('ROW')==n+5242152-gross and l.cash('NFC')==sum(free.values())+gross-5242152
 checks.append((lab,n,gross,5242152))
for i in range(1,500):
 if any(spread(i+1,w)[k]<spread(i,w)[k] for k in w):
  assert simultaneous(i,i+1,1,dict.fromkeys(w,0),w)[0]==i
  checks.append(('rounding_reject',1,i,i));break
assert len(checks)==8
print('joint checks',len(checks))

