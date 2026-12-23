from tests26 import *
os.chdir('run')
sync6.bids25={}
js,q,_=bid(120,0,160,200,2)
assert all(t['ready'] for t in js)
for j in js:j['project']='16-'+str(j['idx'])
tx=[{}];cash={'HH':40,'NFC':120};w=Wallet(120)
c={'refunds26':[dict(project='1-1',idx=1,route='external',balance=4000000,month=15)]}
r.prepay(tx,cash,w,16)
assert w.usable('F2')==160 and cash=={'HH':0,'NFC':160}
assert sum(a.A['advance26'])==40 and len(tx)==3
paid=[]
for month,room in [(16,160),(17,3999840)]:
 x={}
 r.repayments26(c,tx,month,Wallet(room),a.A['firm'],lambda k,v:paid.append(int(v[1])),x)
 assert x['returns26'][0]['project']=='1-1' and a.A['advance26'][1]==20
assert not c['refunds26'] and paid==[160,3999840] and len({t['tx_id'] for t in tx[1:]})==4
os.chdir('..')
write('extra',[dict(check='two orders and prior refund coexist',paid1=paid[0],paid2=paid[1],new_advance=40,passed=1)])
